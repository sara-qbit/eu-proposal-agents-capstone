"""Agent context is request-scoped: each run sees only its own, and nothing remains after it."""

import asyncio
import json

import pytest
import pytest_asyncio
from langchain_core.messages import AIMessage

from app.agents import actions
from app.agents.context import current_ctx
from app.agents.guard import GuardCheck
from app.db import repositories as repo
from app.graphs import runtime
from app.llm import Usage
from tests.conftest import signed_in_client


class ContextEchoModel:
    """Fake chat model: answers with the Workspace id of the context it sees, across a pause."""

    def __init__(self, fail: bool = False):
        self.fail = fail
        self.seen: list[tuple[str, str]] = []
        self.log: list[str] = []  # "in"/"out" per call, to show runs overlapped
        # calls that wait for each other inside the model (C22, ticket 25: a timed sleep let
        # one run finish before the other started when the machine was busy)
        self.calls_to_wait_for = 1
        self._all_in = asyncio.Event()

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages, config=None):
        before = current_ctx().workspace_id
        self.log.append("in")
        if self.log.count("in") >= self.calls_to_wait_for:
            self._all_in.set()
        await asyncio.wait_for(self._all_in.wait(), timeout=30)
        await asyncio.sleep(0.05)  # let a concurrent run interleave here
        after = current_ctx().workspace_id
        self.log.append("out")
        self.seen.append((before, after))
        if self.fail:
            raise RuntimeError("model down")
        return AIMessage(f"ws={after}")


@pytest_asyncio.fixture
async def agents_on(clean_db, llm_on, monkeypatch):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())

    async def allowed(text, model, **kwargs):
        return GuardCheck(checked=True)

    monkeypatch.setattr(actions, "check_message", allowed)
    model = ContextEchoModel()
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)
    return model


def no_context() -> bool:
    try:
        current_ctx()
    except LookupError:
        return True
    return False


async def collect(gen) -> list[dict]:
    return [event async for event in gen]


async def test_context_is_set_during_a_run_and_gone_after_it(agents_on):
    ws = await repo.create_workspace()
    events = await collect(actions.run_action(ws, "chat_sea", None, {"message": "hello"}))
    assert {"type": "message", "text": f"ws={ws.id}"} in events
    assert agents_on.seen == [(ws.id, ws.id)]
    assert no_context()


async def test_no_context_remains_after_a_failed_run(agents_on):
    agents_on.fail = True
    ws = await repo.create_workspace()
    with pytest.raises(RuntimeError, match="model down"):
        await collect(actions.run_action(ws, "chat_sea", None, {"message": "hello"}))
    assert agents_on.seen == [(ws.id, ws.id)]
    assert no_context()


class ArxivModel:
    """Fake chat model: first asks to read an arXiv paper, then answers with the tool's reply."""

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages, config=None):
        tool_replies = [m.content for m in messages if m.type == "tool"]
        if not tool_replies:
            return AIMessage("", tool_calls=[{
                "name": "fetch_arxiv_fulltext", "id": "a1",
                "args": {"arxiv_ids": ["2611.18298"], "titles": ["Grid paper"]},
            }])  # fmt: skip
        return AIMessage(f"{current_ctx().workspace_id}: {tool_replies[-1]}")


async def test_a_paused_run_keeps_no_context_and_resumes_with_its_own(agents_on, monkeypatch):
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: ArxivModel())
    real_make_context = actions.make_context

    async def arxiv_context(ws, model):
        return (await real_make_context(ws, model)).model_copy(update={"use_arxiv": True})

    async def not_cached(self, arxiv_id):
        return False

    monkeypatch.setattr(actions, "make_context", arxiv_context)
    monkeypatch.setattr("app.tools.agent_tools.ArxivClient.is_cached", not_cached)
    ws = await repo.create_workspace()

    events = await collect(actions.run_action(ws, "chat_sea", None, {"message": "read it"}))
    pause = next(e for e in events if e["type"] == "interrupt")
    assert pause["value"]["type"] == "arxiv_consent"
    assert no_context()

    ws = await repo.get_workspace(ws.id)
    events = await collect(actions.resume_action(ws, pause["thread_id"], {"action": "skip"}))
    message = next(e for e in events if e["type"] == "message")
    assert message["text"] == f"{ws.id}: The user skipped arXiv full texts: use the abstracts only."
    assert no_context()


async def test_concurrent_actions_never_see_each_others_context(agents_on):
    agents_on.calls_to_wait_for = 2  # each run waits inside the model until the other is there too
    async with signed_in_client() as client:

        async def chat(ws_id: str) -> list[dict]:
            events = []
            url = f"/api/workspaces/{ws_id}/actions/chat_sea"
            async with client.stream("POST", url, json={"message": "hello"}) as r:
                async for line in r.aiter_lines():
                    if line.startswith("data:"):
                        events.append(json.loads(line[5:]))
            return events

        a, b = [(await client.post("/api/workspaces")).json()["id"] for _ in range(2)]
        events_a, events_b = await asyncio.gather(chat(a), chat(b))

    assert {"type": "message", "text": f"ws={a}"} in events_a
    assert {"type": "message", "text": f"ws={b}"} in events_b
    assert agents_on.log[:2] == ["in", "in"]  # both runs were inside the model at once
    assert sorted(agents_on.seen) == sorted([(a, a), (b, b)])


async def test_a_draft_in_review_resumes_with_its_own_context(agents_on, monkeypatch):
    from app.agents import drafting

    seen: list[str] = []

    async def fake_structured_call(schema, system, user, model_key=None, **kwargs):
        seen.append(current_ctx().workspace_id)
        if schema is drafting.Evaluation:
            return schema(excellence=4, impact=4, implementation=4, outcomes=[], strengths=[],
                          weaknesses=[], summary="Good."), Usage()  # fmt: skip
        return schema(parts=[]), Usage()

    async def no_hits(*args, **kwargs):
        return [], Usage()

    monkeypatch.setattr(drafting, "structured_call", fake_structured_call)
    monkeypatch.setattr(drafting, "search_knowledge", no_hits)
    ws = await repo.create_workspace()

    events = await collect(actions.run_action(ws, "pager", None, {}))
    pause = next(e for e in events if e["type"] == "interrupt")
    assert pause["value"]["type"] == "draft_review"
    assert no_context()
    written_first = len(seen)

    ws = await repo.get_workspace(ws.id)
    events = await collect(actions.resume_action(ws, pause["thread_id"], {"decision": "revise"}))
    pause = next(e for e in events if e["type"] == "interrupt")  # the revised draft
    assert len(seen) > written_first and set(seen) == {ws.id}
    assert no_context()

    ws = await repo.get_workspace(ws.id)
    events = await collect(actions.resume_action(ws, pause["thread_id"], {"decision": "accept"}))
    result = next(e for e in events if e["type"] == "result")
    assert result["agent_data"]["pager"]["status"] == "accepted"
    assert no_context()
