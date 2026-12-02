"""Model checks at startup, fallback model and health endpoint (ticket 03).

Tested through the health endpoint, the startup check (with a fake OpenRouter model list) and
agent Actions whose chosen model fails."""

import json

import httpx
import openai
import pytest
import pytest_asyncio
from langchain_core.messages import AIMessage

from app import model_checks
from app.api.main import app
from app.config import MODELS
from app.graphs import runtime


def catalogue() -> dict:
    """OpenRouter's /models answer listing every configured model at its configured price."""
    data = [
        {
            "id": m.openrouter_id,
            "pricing": {"prompt": str(m.price_in / 1e6), "completion": str(m.price_out / 1e6)},
        }
        for m in MODELS.values()
    ]
    return {"data": data}


def openrouter(body: dict | None = None, status: int = 200) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/models")
        return httpx.Response(status, json=body or {})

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
    await model_checks.run_model_checks(openrouter(catalogue()))

    body = await health(client)

    assert body["ok"] is True
    assert body["database"] == {"ok": True}
    assert body["llm"]["configured"] is True
    assert body["llm"]["reachable"] is True
    assert body["models"]["status"] == "ok"
    assert body["models"]["problems"] == []


# --- model checks at startup --------------------------------------------------------------


async def test_wrong_model_id_is_reported_by_health_and_the_app_still_starts(
    client, llm_on, monkeypatch
):
    offered = catalogue()  # what OpenRouter really offers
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
    body = catalogue()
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


async def test_unknown_fallback_model_is_reported(client, llm_on):
    llm_on.fallback_model = "gpt-9"
    try:
        await model_checks.run_model_checks(openrouter(catalogue()))
    finally:
        llm_on.fallback_model = "gemini"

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


# --- fallback model -----------------------------------------------------------------------


def api_error(status: int, message: str) -> openai.APIStatusError:
    response = httpx.Response(status, request=httpx.Request("POST", "https://openrouter.test"))
    cls = {404: openai.NotFoundError, 401: openai.AuthenticationError}.get(
        status, openai.APIStatusError
    )
    return cls(message, response=response, body=None)


class KeyedModel:
    """Fake chat model for one model key; the keys in `failing` raise `error` on every call."""

    def __init__(self, key: str | None, failing: set[str], error: Exception, calls: list):
        self.key, self.failing, self.error, self.calls = key, failing, error, calls
        self.schema = None

    def bind_tools(self, tools):
        return self

    def with_structured_output(self, schema, **kwargs):
        self.schema = schema
        return self

    async def ainvoke(self, messages, config=None):
        self.calls.append(self.key)
        if self.key in self.failing:
            raise self.error
        raw = AIMessage(f"answer from {self.key}", usage_metadata={
            "input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100})  # fmt: skip
        if self.schema is not None:  # the guard's structured call
            return {"raw": raw, "parsed": self.schema(allowed=True, reason="on topic")}
        return raw


@pytest.fixture
def models(monkeypatch):
    """Every LLM call (guard and agents) goes to KeyedModel; configure failures per test."""
    state = {"failing": set(), "error": api_error(404, "No endpoints found"), "calls": []}

    def factory(model_key=None, **kwargs):
        return KeyedModel(model_key, state["failing"], state["error"], state["calls"])

    monkeypatch.setattr("app.llm.get_chat_model", factory)
    monkeypatch.setattr("app.graphs.react.get_chat_model", factory)
    return state


@pytest_asyncio.fixture
async def action_client(client, llm_on):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    return client


async def run(client, action: str, **body) -> list[dict]:
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    events = []
    async with client.stream("POST", f"/api/workspaces/{ws_id}/actions/{action}", json=body) as r:
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    return events


FALLBACK_NOTICE = "Opus 5.5 was unavailable, so Gemini answered instead."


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
    models["failing"] = {"opus-5.5"}
    models["error"] = error

    events = await run(action_client, "chat_sea", model="opus-5.5", message="Which partners?")

    assert not [e for e in events if e["type"] == "error"]
    message = next(e for e in events if e["type"] == "message")
    assert message["text"] == "answer from gemini"
    assert {"type": "notice", "text": FALLBACK_NOTICE} in events
    result = next(e for e in events if e["type"] == "result")
    assert result["model_notice"] == FALLBACK_NOTICE
    # the agent's answer (1000 in / 100 out tokens) is priced at the fallback's rates
    assert result["usage"]["cost_usd"] == pytest.approx((1000 * 0.30 + 100 * 2.50) / 1e6)


async def test_working_model_gives_no_notice(action_client, models):
    events = await run(action_client, "chat_sea", model="opus-5.5", message="Which partners?")

    assert next(e for e in events if e["type"] == "message")["text"] == "answer from opus-5.5"
    assert not [e for e in events if e["type"] == "notice"]
    assert next(e for e in events if e["type"] == "result")["model_notice"] == ""


async def test_other_errors_do_not_switch_models(action_client, models):
    models["failing"] = {"opus-5.5", "gemini"}
    models["error"] = api_error(401, "Invalid API key")

    events = await run(action_client, "chat_sea", model="opus-5.5", message="Which partners?")

    assert "gemini" not in models["calls"]
    assert [e["type"] for e in events][-1] == "error"


async def test_fallback_model_failing_too_is_an_error(action_client, models):
    models["failing"] = {"opus-5.5", "gemini"}

    events = await run(action_client, "assess_idea", model="opus-5.5", message="A soil sensor")

    assert [e["type"] for e in events][-1] == "error"
    assert not [e for e in events if e["type"] == "notice"]
