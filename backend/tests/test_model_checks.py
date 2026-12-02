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


@pytest.fixture(autouse=True)
def fresh_model_check(monkeypatch):
    """Each test starts with the model check not run (a test's report never leaks out)."""
    monkeypatch.setattr(model_checks, "_report", model_checks.ModelCheckReport(status="unchecked"))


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
    wrong = MODELS["gemini"].model_copy(update={"openrouter_id": "google/gemini-3.5-flash-lite-x"})
    monkeypatch.setitem(MODELS, "gemini", wrong)

    report = await model_checks.run_model_checks(openrouter(offered))  # does not raise

    assert report.status == "problems"
    resp = await client.get("/api/health")
    assert resp.status_code == 200  # a wrong model does not make the app unhealthy
    body = resp.json()
    assert body["ok"] is True
    assert body["models"]["status"] == "problems"
    assert body["models"]["problems"] == [
        {"model": "gemini", "problem": "OpenRouter has no model 'google/gemini-3.5-flash-lite-x'."}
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
        meta = {}
        if self.key in self.state["reported_cost"]:  # OpenRouter's own cost for the call
            meta = {"token_usage": {"cost": self.state["reported_cost"][self.key]}}
        raw = AIMessage(f"answer from {self.key}", response_metadata=meta, usage_metadata={
            "input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100})  # fmt: skip
        if self.schema is None:
            return raw
        if self.key in self.state["malformed"]:  # an answer that does not fit the schema
            return {"raw": raw, "parsed": None, "parsing_error": "not valid JSON"}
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
        "malformed": set(),
        "reported_cost": {},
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


FALLBACK_NOTICE = "gpt-6-luna is unavailable, so Gemini 2.5 Flash Lite answers instead."
FLASH_COST = (1000 * 0.10 + 100 * 0.40) / 1e6  # 1000 in / 100 out at Gemini 2.5 Flash Lite's
# the user's chain (2026-12-02): non-Chinese models Turing's OpenRouter guardrail allows
CHAIN = ["gemini-2.5-flash-lite", "claude-haiku-5.5"]  # Gemini 2.5 Flash Lite removed: too slow
LUNA = "gpt-6-luna"


@pytest.mark.parametrize(
    "error",
    [
        api_error(404, "No endpoints found for openai/gpt-6-luna."),
        api_error(400, "openai/gpt-6-luna is not a valid model ID"),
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
    assert message["text"].endswith(
        "answer from gemini-2.5-flash-lite"
    )  # after the safety-check note
    assert {"type": "notice", "text": FALLBACK_NOTICE} in events
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == FALLBACK_NOTICE
    # the agent's answer (1000 in / 100 out tokens) is priced at the fallback's rates
    assert result["usage"]["cost_usd"] == pytest.approx(FLASH_COST)


async def test_a_failed_model_is_not_retried_and_not_asked_again(action_client, models):
    models["failing"] = {LUNA: always}
    models["error"] = api_error(503, "No available providers")

    await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    # the safety check asks only gpt-6-luna; the agent asks it once, then Gemini 2.5 Flash Lite
    assert models["calls"] == [LUNA, LUNA, "gemini-2.5-flash-lite"]


async def test_a_passing_error_is_retried_on_the_same_model(action_client, models):
    models["failing"] = {LUNA: lambda n: n == 0}  # the first call fails once
    models["error"] = api_error(500, "Internal server error")

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from gpt-6-luna"
    assert not [e for e in events if e["type"] == "notice"]
    assert "gemini-2.5-flash-lite" not in models["calls"]


async def test_working_model_gives_no_notice(action_client, models):
    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from gpt-6-luna"
    assert not [e for e in events if e["type"] == "notice"]
    assert next(e for e in events if e["type"] == "result")["model_notice"] == ""


async def test_other_errors_do_not_switch_models(action_client, models):
    models["failing"] = {LUNA: always, "gemini-2.5-flash-lite": always}
    models["error"] = api_error(401, "Invalid API key")

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert "gemini-2.5-flash-lite" not in models["calls"]
    assert [e["type"] for e in events][-1] == "error"


async def test_every_model_in_the_chain_failing_is_an_error(action_client, models):
    models["failing"] = {m: always for m in [LUNA, *CHAIN]}

    events = await run(action_client, "assess_idea", model=LUNA, message="A soil sensor")

    assert [e["type"] for e in events][-1] == "error"
    assert not [e for e in events if e["type"] == "result"]


async def test_the_chain_goes_on_cheapest_first(action_client, models):
    models["failing"] = {LUNA: always, "gemini-2.5-flash-lite": always}

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"].endswith(
        "answer from claude-haiku-5.5"
    )
    notices = [e["text"] for e in events if e["type"] == "notice"]
    assert notices == [
        "gpt-6-luna is unavailable, so Gemini 2.5 Flash Lite answers instead.",
        "Gemini 2.5 Flash Lite is unavailable, so Claude Haiku 5.5 answers instead.",
    ]
    result = next(e for e in events if e["type"] == "result")
    assert (
        result["model_notice"] == "gpt-6-luna is unavailable, so Claude Haiku 5.5 answers instead."
    )


async def test_another_chosen_model_falls_back_to_gpt_6_luna_first(action_client, models):
    models["failing"] = {"gemini": always}

    events = await run(action_client, "chat_sea", model="gemini", message="Which partners?")

    message = next(e for e in events if e["type"] == "message")["text"]
    assert message.endswith("answer from gpt-6-luna")
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == "Gemini is unavailable, so gpt-6-luna answers instead."


async def test_the_selector_offers_only_models_that_work_with_the_key(client):
    """Turing's OpenRouter guardrail blocks Opus 5.5 and Llama 4 Scout (live, 2026-12-02);
    fallback-only models are not offered either."""
    body = (await client.get("/api/models")).json()

    assert body["default"] == LUNA
    assert [m["key"] for m in body["models"]] == [LUNA, "gemini"]


def test_claude_haiku_asks_for_providers_that_support_all_parameters(llm_on):
    """Two of Claude Haiku 5.5's five providers have no structured output."""
    chat = llm.get_chat_model("claude-haiku-5.5")

    assert chat.model_name == "anthropic/claude-haiku-5.5"
    assert chat.extra_body["provider"] == {"require_parameters": True}
    assert chat.extra_body["usage"] == {"include": True}  # OpenRouter reports each call's cost


def test_gpt_6_luna_goes_to_its_cheapest_provider(llm_on):
    """Live (2026-12-02): require_parameters leaves gpt-6-luna no endpoint at all (404)."""
    chat = llm.get_chat_model(LUNA)

    assert chat.extra_body["provider"] == {"sort": "price"}


# --- the safety check never falls back ----------------------------------------------------


async def test_the_safety_check_never_uses_a_fallback_model(action_client, models):
    models["failing"] = {LUNA: always}

    events = await run(action_client, "assess_idea", model=LUNA, message="A soil sensor")

    error = next(e for e in events if e["type"] == "error")
    assert "safety check for messages is unavailable" in error["message"]
    assert models["calls"] == [LUNA]  # no other model judged the message


async def test_a_chat_without_safety_check_answers_without_tools(action_client, models):
    models["failing"] = {LUNA: always}

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    message = next(e for e in events if e["type"] == "message")["text"]
    assert "safety check is unavailable" in message


# --- malformed answers --------------------------------------------------------------------


async def test_a_malformed_answer_from_a_fallback_model_goes_to_the_next(client, llm_on, models):
    models["failing"] = {LUNA: always}
    models["malformed"] = {"gemini-2.5-flash-lite"}
    models["answers"]["ExtractedConditions"] = ExtractedConditions()
    ws = await workspace_on_call(client)

    body = (await client.get(f"/api/workspaces/{ws}/eligibility?model=gpt-6-luna")).json()

    assert models["calls"] == [
        LUNA,
        "gemini-2.5-flash-lite",
        "gemini-2.5-flash-lite",
        "claude-haiku-5.5",
    ]  # 1 retry each
    assert body["model_notice"] == "gpt-6-luna is unavailable, so Claude Haiku 5.5 answers instead."


async def test_a_malformed_answer_from_gpt_6_luna_is_not_passed_on(client, llm_on, models):
    models["malformed"] = {LUNA}
    ws = await workspace_on_call(client)

    body = (await client.get(f"/api/workspaces/{ws}/eligibility?model=gpt-6-luna")).json()

    assert models["calls"] == [LUNA, LUNA]  # its one retry, then the rules stay unchecked
    assert body["model_notice"] == ""


# --- costs as OpenRouter reports them -----------------------------------------------------


async def test_the_cost_openrouter_reports_is_used(action_client, models):
    models["reported_cost"] = {LUNA: 0.0042}
    ws = await new_workspace(action_client)

    events = await run(action_client, "chat_sea", ws, model=LUNA, message="Which partners?")

    result = next(e for e in events if e["type"] == "result")
    assert result["usage"]["cost_usd"] == pytest.approx(0.0042)  # the agent's answer
    usage = (await action_client.get(f"/api/workspaces/{ws}/usage")).json()
    assert usage["cost_usd"] == pytest.approx(2 * 0.0042)  # with the safety check


# --- a fallback model OpenRouter does not have is skipped ---------------------------------


async def test_a_missing_fallback_model_is_skipped(action_client, models):
    offered = chat_catalogue()
    offered["data"] = [m for m in offered["data"] if m["id"] != "google/gemini-2.5-flash-lite"]
    await model_checks.run_model_checks(openrouter(offered))
    models["failing"] = {LUNA: lambda n: n >= 1}  # the safety check works, the agent fails

    events = await run(action_client, "chat_sea", model=LUNA, message="Which partners?")

    assert (
        next(e for e in events if e["type"] == "message")["text"] == "answer from claude-haiku-5.5"
    )
    assert "gemini-2.5-flash-lite" not in models["calls"]


async def test_costs_are_logged_under_the_model_that_answered(action_client, models):
    models["failing"] = {LUNA: lambda n: n >= 1}  # the guard works, the agent fails
    ws = await new_workspace(action_client)

    await run(action_client, "chat_sea", ws, model=LUNA, message="Which partners?")

    usage = (await action_client.get(f"/api/workspaces/{ws}/usage")).json()
    assert set(usage["by_model"]) == {LUNA, "gemini-2.5-flash-lite"}
    assert usage["by_model"]["gemini-2.5-flash-lite"] == pytest.approx(FLASH_COST)


async def test_the_chat_history_keeps_the_notice(action_client, models):
    models["failing"] = {LUNA: always}
    ws = await new_workspace(action_client)

    await run(action_client, "chat_sea", ws, model=LUNA, message="Which partners?")

    history = (await action_client.get(f"/api/workspaces/{ws}/chat/sea")).json()
    assert history[-2:] == [
        {"role": "agent", "text": "answer from gemini-2.5-flash-lite"},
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
    assert after == "answer from gemini-2.5-flash-lite"
    assert (
        next(e for e in events if e["type"] == "message")["text"]
        == "answer from gemini-2.5-flash-lite"
    )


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


def sse(*chunks: dict) -> bytes:
    lines = [f"data: {json.dumps(c)}\n\n" for c in chunks] + ["data: [DONE]\n\n"]
    return "".join(lines).encode()


async def test_a_streamed_answer_is_counted_at_the_cost_openrouter_sends(llm_on):
    """OpenRouter puts the cost in the last piece of a streamed answer (usage.cost)."""
    base = {"id": "gen-1", "object": "chat.completion.chunk", "created": 1, "model": "x"}
    body = sse(
        {**base, "choices": [{"index": 0, "delta": {"role": "assistant", "content": "Hi"}}]},
        {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}]},
        {**base, "choices": [], "usage": {"prompt_tokens": 5, "completion_tokens": 1,
                                          "total_tokens": 6, "cost": 0.0000123}},
    )  # fmt: skip

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=body, headers={"content-type": "text/event-stream"})

    chat = llm.get_chat_model(LUNA, http_async_client=httpx.AsyncClient(
        transport=httpx.MockTransport(handler)))  # fmt: skip
    final = None
    async for piece in chat.astream("Say hi"):
        final = piece if final is None else final + piece

    assert final.content == "Hi"
    assert llm.usage_from_message(final, LUNA).cost_usd == pytest.approx(0.0000123)
