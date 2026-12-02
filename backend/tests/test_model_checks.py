"""Model checks at startup, fallback model and health endpoint (ticket 03).

Tested through the health endpoint, the background model check (with a fake OpenRouter model
list) and agent Actions, eligibility and the call brief when the chosen model fails."""

import asyncio
import json
from datetime import date

import httpx
import openai
import pytest
import pytest_asyncio
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, AIMessageChunk
from langchain_core.outputs import ChatGeneration, ChatGenerationChunk, ChatResult

from app import llm, model_checks
from app.agents.call_rules import ExtractedCondition, ExtractedConditions
from app.agents.schemas import CallBrief
from app.api.main import app
from app.config import EMBEDDING_MODEL, EMBEDDING_PRICE, MODELS
from app.db import repositories as repo
from app.domain.calls import Call
from app.graphs import runtime


def chat_catalogue() -> dict:
    """OpenRouter's /models answer listing every configured model at its configured price."""
    data = [
        {
            "id": m.openrouter_id,
            "pricing": {"prompt": str(m.price_in / 1e6), "completion": str(m.price_out / 1e6)},
        }
        for m in MODELS.values()
    ]
    return {"data": data}


def embeddings_catalogue() -> dict:
    """OpenRouter's /embeddings/models answer with the configured embedding model."""
    pricing = {"prompt": str(EMBEDDING_PRICE / 1e6), "completion": "0"}
    return {"data": [{"id": EMBEDDING_MODEL, "pricing": pricing}]}


def openrouter(
    chat: dict | None = None, embeddings: dict | None = None, status: int = 200
) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/embeddings/models"):
            return httpx.Response(status, json=embeddings or embeddings_catalogue())
        assert request.url.path.endswith("/models")
        return httpx.Response(status, json=chat or chat_catalogue())

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest_asyncio.fixture
async def client(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def health(client) -> dict:
    return (await client.get("/api/health")).json()


# --- health -------------------------------------------------------------------------------


async def test_health_shows_database_provider_and_models(client, llm_on):
    await model_checks.run_model_checks(openrouter())

    body = await health(client)

    assert body["ok"] is True
    assert body["database"] == {"ok": True}
    assert body["llm"]["configured"] is True
    assert body["llm"]["reachable"] is True
    assert body["models"]["status"] == "ok"
    assert body["models"]["problems"] == []


# --- model checks -------------------------------------------------------------------------


async def test_wrong_model_id_is_reported_by_health_and_the_app_still_starts(
    client, llm_on, monkeypatch
):
    offered = chat_catalogue()  # what OpenRouter really offers
    wrong = MODELS["llama"].model_copy(update={"openrouter_id": "meta-llama/llama-4-scuot"})
    monkeypatch.setitem(MODELS, "llama", wrong)

    report = await model_checks.run_model_checks(openrouter(offered))  # does not raise

    assert report.status == "problems"
    resp = await client.get("/api/health")
    assert resp.status_code == 200  # a wrong model does not make the app unhealthy
    body = resp.json()
    assert body["ok"] is True
    assert body["models"]["status"] == "problems"
    assert body["models"]["problems"] == [
        {"model": "llama", "problem": "OpenRouter has no model 'meta-llama/llama-4-scuot'."}
    ]


async def test_a_changed_price_is_reported(client, llm_on):
    body = chat_catalogue()
    body["data"][0]["pricing"] = {"prompt": "0.0000002", "completion": "0.0000005"}

    await model_checks.run_model_checks(openrouter(body))

    problems = (await health(client))["models"]["problems"]
    assert problems == [
        {
            "model": "gpt-6-luna",
            "problem": "Price differs: configured $0.1 / $0.5, OpenRouter $0.2 / $0.5 per 1M "
            "tokens (input / output).",
        }
    ]


async def test_a_variable_price_is_not_reported(client, llm_on):
    body = chat_catalogue()
    body["data"][0]["pricing"] = {"prompt": "-1", "completion": "-1"}  # OpenRouter: varies

    report = await model_checks.run_model_checks(openrouter(body))

    assert report.status == "ok"


async def test_the_embedding_model_is_checked(client, llm_on):
    embeddings = {"data": [{"id": EMBEDDING_MODEL, "pricing": {"prompt": "0.0000001"}}]}

    await model_checks.run_model_checks(openrouter(embeddings=embeddings))

    problems = (await health(client))["models"]["problems"]
    assert problems == [
        {
            "model": "embeddings",
            "problem": "Price differs: configured $0.02, OpenRouter $0.1 per 1M tokens.",
        }
    ]


async def test_a_missing_embedding_model_is_reported(client, llm_on):
    await model_checks.run_model_checks(openrouter(embeddings={"data": []}))

    problems = (await health(client))["models"]["problems"]
    assert problems == [
        {"model": "embeddings", "problem": f"OpenRouter has no model '{EMBEDDING_MODEL}'."}
    ]


async def test_unknown_fallback_model_is_reported(client, llm_on):
    chain = llm_on.fallback_models
    llm_on.fallback_models = ["gemini", "gpt-9"]
    try:
        await model_checks.run_model_checks(openrouter())
    finally:
        llm_on.fallback_models = chain

    problems = (await health(client))["models"]["problems"]
    assert problems == [
        {"model": "gpt-9", "problem": "The fallback model 'gpt-9' is not a configured model."}
    ]


async def test_unreadable_model_list_leaves_the_models_unchecked(client, llm_on):
    report = await model_checks.run_model_checks(openrouter(status=503))  # does not raise

    assert report.status == "unchecked"
    body = await health(client)
    assert body["ok"] is True
    assert body["llm"]["reachable"] is False
    assert body["models"]["detail"] == "OpenRouter's model list is not available."


async def test_the_check_runs_again_once_openrouter_is_back(client, llm_on):
    status = {"code": 503}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/embeddings/models"):
            return httpx.Response(status["code"], json=embeddings_catalogue())
        return httpx.Response(status["code"], json=chat_catalogue())

    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    task = asyncio.create_task(model_checks.keep_checking(http, retry_after=0.01))
    try:
        for _ in range(200):  # first run: OpenRouter is down
            if model_checks.latest_report().checked_at:
                break
            await asyncio.sleep(0.01)
        assert (await health(client))["llm"]["reachable"] is False
        status["code"] = 200  # OpenRouter is back
        for _ in range(200):
            if model_checks.latest_report().status == "ok":
                break
            await asyncio.sleep(0.01)
        body = await health(client)
        assert body["llm"]["reachable"] is True
        assert body["models"]["status"] == "ok"
    finally:
        task.cancel()


# --- fallback model -----------------------------------------------------------------------


def api_error(status: int, message: str) -> openai.APIStatusError:
    response = httpx.Response(status, request=httpx.Request("POST", "https://openrouter.test"))
    cls = {404: openai.NotFoundError, 401: openai.AuthenticationError}.get(
        status, openai.APIStatusError
    )
    return cls(message, response=response, body=None)


def always(n: int) -> bool:
    return True


class KeyedModel:
    """Fake chat model for one model key. `failing[key](n)` says whether the key's n-th call
    (from 0) raises `error`. Structured calls answer from `answers` by schema name."""

    def __init__(self, key: str | None, state: dict):
        self.key, self.state = key, state
        self.schema = None

    def bind_tools(self, tools):
        return self

    def with_structured_output(self, schema, **kwargs):
        self.schema = schema
        return self

    async def ainvoke(self, messages, config=None):
        calls = self.state["calls"]
        n = calls.count(self.key)
        calls.append(self.key)
        fails = self.state["failing"].get(self.key)
        if fails is not None and fails(n):
            raise self.state["error"]
        raw = AIMessage(f"answer from {self.key}", usage_metadata={
            "input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100})  # fmt: skip
        if self.schema is None:
            return raw
        answer = self.state["answers"].get(self.schema.__name__)
        if answer is None:  # the guard
            answer = self.schema(allowed=True, reason="on topic")
        return {"raw": raw, "parsed": answer}


@pytest.fixture
def models(monkeypatch):
    """Every LLM call (guard, agents, eligibility, call brief) goes to KeyedModel."""
    state = {
        "failing": {},
        "error": api_error(404, "No endpoints found"),
        "calls": [],
        "answers": {},
    }

    def factory(model_key=None, **kwargs):
        return KeyedModel(model_key, state)

    monkeypatch.setattr("app.llm.get_chat_model", factory)
    monkeypatch.setattr("app.graphs.react.get_chat_model", factory)
    monkeypatch.setattr(llm, "RETRY_DELAY", 0)
    return state


@pytest_asyncio.fixture
async def action_client(client, llm_on):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    return client


async def new_workspace(client) -> str:
    return (await client.post("/api/workspaces")).json()["id"]


async def run(client, action: str, ws_id: str | None = None, **body) -> list[dict]:
    ws_id = ws_id or await new_workspace(client)
    events = []
    async with client.stream("POST", f"/api/workspaces/{ws_id}/actions/{action}", json=body) as r:
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    return events


FALLBACK_NOTICE = "gpt-6-luna is unavailable, so Solar Mini answers instead."
SOLAR_COST = (1000 * 0.01 + 100 * 0.04) / 1e6  # 1000 in / 100 out tokens at Solar Mini's rates
LUNA = "gpt-6-luna"


@pytest.mark.parametrize(
    "error",
    [
        api_error(404, "No endpoints found for anthropic/claude-opus-5.5."),
        api_error(400, "anthropic/claude-opus-5.5 is not a valid model ID"),
        api_error(502, "Provider returned error"),
        api_error(503, "No available providers"),
    ],
)
async def test_chosen_model_fails_and_the_fallback_answers(action_client, models, error):
    models["failing"] = {LUNA: always}
    models["error"] = error

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert not [e for e in events if e["type"] == "error"]
    message = next(e for e in events if e["type"] == "message")
    assert message["text"] == "answer from solar-mini"
    assert {"type": "notice", "text": FALLBACK_NOTICE} in events
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == FALLBACK_NOTICE
    # the agent's answer (1000 in / 100 out tokens) is priced at the fallback's rates
    assert result["usage"]["cost_usd"] == pytest.approx(SOLAR_COST)


async def test_a_failed_model_is_not_retried_and_not_asked_again(action_client, models):
    models["failing"] = {LUNA: always}
    models["error"] = api_error(503, "No available providers")

    await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    # the guard asks gpt-6-luna once, then Solar Mini; the agent goes straight to Solar Mini
    assert models["calls"] == [LUNA, "solar-mini", "solar-mini"]


async def test_a_passing_error_is_retried_on_the_same_model(action_client, models):
    models["failing"] = {LUNA: lambda n: n == 0}  # the first call fails once
    models["error"] = api_error(500, "Internal server error")

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from gpt-6-luna"
    assert not [e for e in events if e["type"] == "notice"]
    assert "solar-mini" not in models["calls"]


async def test_working_model_gives_no_notice(action_client, models):
    events = await run(action_client, "chat_sea", model="opus-5.5", message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from opus-5.5"
    assert not [e for e in events if e["type"] == "notice"]
    assert next(e for e in events if e["type"] == "result")["model_notice"] == ""


async def test_other_errors_do_not_switch_models(action_client, models):
    models["failing"] = {LUNA: always, "solar-mini": always}
    models["error"] = api_error(401, "Invalid API key")

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert "solar-mini" not in models["calls"]
    assert [e["type"] for e in events][-1] == "error"


async def test_every_model_in_the_chain_failing_is_an_error(action_client, models):
    models["failing"] = {m: always for m in [LUNA, "gemini", "mistral-nemo", "solar-mini"]}

    events = await run(action_client, "assess_idea", model=LUNA, message="A soil sensor")

    assert [e["type"] for e in events][-1] == "error"
    assert not [e for e in events if e["type"] == "result"]


async def test_the_chain_goes_on_cheapest_first_then_gemini(action_client, models):
    models["failing"] = {LUNA: always, "solar-mini": always}

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from mistral-nemo"
    notices = [e["text"] for e in events if e["type"] == "notice"]
    assert notices == [
        "gpt-6-luna is unavailable, so Solar Mini answers instead.",
        "Solar Mini is unavailable, so Mistral Nemo answers instead.",
    ]
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == "gpt-6-luna is unavailable, so Mistral Nemo answers instead."

    models["failing"]["mistral-nemo"] = always
    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from gemini"


async def test_another_chosen_model_falls_back_to_gpt_6_luna_first(action_client, models):
    models["failing"] = {"opus-5.5": always}

    events = await run(action_client, "chat_sea", model="opus-5.5", message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from gpt-6-luna"
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == "Opus 5.5 is unavailable, so gpt-6-luna answers instead."


async def test_fallback_only_models_are_not_in_the_selector(client):
    body = (await client.get("/api/models")).json()

    assert body["default"] == LUNA
    assert [m["key"] for m in body["models"]] == [LUNA, "opus-5.5", "gemini", "llama"]


def test_every_request_asks_for_providers_that_support_all_parameters(llm_on):
    chat = llm.get_chat_model("mistral-nemo")

    assert chat.model_name == "mistralai/mistral-nemo"
    assert chat.extra_body == {"provider": {"require_parameters": True}}


async def test_costs_are_logged_under_the_model_that_answered(action_client, models):
    models["failing"] = {LUNA: lambda n: n >= 1}  # the guard works, the agent fails
    ws = await new_workspace(action_client)

    await run(action_client, "chat_sea", ws, model=LUNA, message="Which partners?")

    usage = (await action_client.get(f"/api/workspaces/{ws}/usage")).json()
    assert set(usage["by_model"]) == {LUNA, "solar-mini"}
    assert usage["by_model"]["solar-mini"] == pytest.approx(SOLAR_COST)


async def test_the_chat_history_keeps_the_notice(action_client, models):
    models["failing"] = {LUNA: always}
    ws = await new_workspace(action_client)

    await run(action_client, "chat_sea", ws, model=LUNA, message="Which partners?")

    history = (await action_client.get(f"/api/workspaces/{ws}/chat/sea")).json()
    assert history[-2:] == [
        {"role": "agent", "text": "answer from solar-mini"},
        {"role": "notice", "text": FALLBACK_NOTICE},
    ]


class StreamingModel(BaseChatModel):
    """Streams 'answer from <key>' word by word; with `breaks`, the provider fails after two
    words (OpenRouter sends an error event inside a stream that started with HTTP 200)."""

    key: str
    breaks: bool = False

    @property
    def _llm_type(self) -> str:
        return "fake-streaming"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise NotImplementedError

    async def _astream(self, messages, stop=None, run_manager=None, **kwargs):
        for i, word in enumerate(["answer ", "from ", self.key]):
            if self.breaks and i == 2:
                request = httpx.Request("POST", "https://openrouter.test")
                raise openai.APIError("Provider disconnected", request=request, body=None)
            yield ChatGenerationChunk(message=AIMessageChunk(content=word))

    async def _agenerate(self, messages, stop=None, run_manager=None, **kwargs):
        text = "".join([c.text async for c in self._astream(messages)])
        return ChatResult(generations=[ChatGeneration(message=AIMessage(text))])


async def test_a_stream_that_breaks_restarts_on_the_fallback(action_client, models, monkeypatch):
    def factory(model_key=None, **kwargs):
        return StreamingModel(key=model_key, breaks=model_key == LUNA)

    monkeypatch.setattr("app.graphs.react.get_chat_model", factory)

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    kinds = [e["type"] for e in events]
    assert "error" not in kinds
    notice = kinds.index("notice")
    assert events[notice]["text"] == FALLBACK_NOTICE
    before = "".join(e["text"] for e in events[:notice] if e["type"] == "token")
    after = "".join(e["text"] for e in events[notice:] if e["type"] == "token")
    assert before == "answer from "  # the broken answer, which the UI clears on the notice
    assert after == "answer from solar-mini"
    assert next(e for e in events if e["type"] == "message")["text"] == "answer from solar-mini"


# --- eligibility and call brief name the fallback -----------------------------------------


CALL = Call(
    id="HORIZON-CL5-2027-D3-01",
    programme="HORIZON",
    action_type="RIA",
    title="Grid flexibility with AI",
    deadline=date(2027, 5, 1),
    expected_outcome="Flexible grids.",
    scope="AI for grid flexibility.",
    conditions="At least three independent legal entities from three Member States.",
)


async def workspace_on_call(client) -> str:
    await repo.upsert_calls([CALL])
    ws = await new_workspace(client)
    await client.patch(f"/api/workspaces/{ws}", json={"target": CALL.id})
    return ws


async def test_eligibility_names_the_fallback_model(client, llm_on, models):
    models["failing"] = {LUNA: always}
    models["answers"]["ExtractedConditions"] = ExtractedConditions(conditions=[
        ExtractedCondition(kind="min_partners", value="3", label="At least 3 partners",
                           quote="At least three independent legal entities", confident=True),
    ])  # fmt: skip
    ws = await workspace_on_call(client)

    body = (await client.get(f"/api/workspaces/{ws}/eligibility?model=gpt-6-luna")).json()

    assert body["model_notice"] == FALLBACK_NOTICE


async def test_call_brief_names_the_fallback_model(client, llm_on, models):
    models["failing"] = {LUNA: always}
    models["answers"]["ExtractedConditions"] = ExtractedConditions()
    models["answers"]["CallBrief"] = CallBrief(
        expected_outcomes=["Flexible grids"], scope_items=["AI for grids"],
        required_activities=[], linked_items=[], regulations=[], cross_cutting=[],
    )  # fmt: skip
    ws = await workspace_on_call(client)

    body = (await client.get(f"/api/workspaces/{ws}/call-brief?model=gpt-6-luna")).json()

    assert body["brief"]["expected_outcomes"] == ["Flexible grids"]
    assert body["model_notice"] == FALLBACK_NOTICE
