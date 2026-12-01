"""v1.4 stale-call fix: every call keeps its own agent results, chats, memories and call texts."""

import httpx
import pytest_asyncio

from app.agents import actions
from app.api.main import app
from app.domain.workspace import WorkPackage, Workspace, switch_call


def _ws_with_results(target: str) -> Workspace:
    ws = Workspace(id="w1", target=target)
    ws.agent_data = {
        "ideas": [{"title": "Idea for A"}],
        "focus_idea": 0,
        "impact_plan": {"outcomes": ["A outcome"]},
        "work_plan": {"risks": []},
        "sea_partners": {"x": 1},
        "kq_answers": {"why": "A why"},
        "last_search": [{"id": "A"}],
    }
    ws.key_answers = {"why": "my A answer"}
    ws.wps = [WorkPackage(id=1, name="A work", start=1, end=12, lead=1)]
    return ws


def test_switch_call_shelves_and_restores():
    ws = _ws_with_results("CALL-A")
    assert switch_call(ws, "CALL-B") is True
    assert ws.target == "CALL-B"
    for key in ("ideas", "focus_idea", "impact_plan", "work_plan", "sea_partners", "kq_answers"):
        assert key not in ws.agent_data, key
    assert ws.key_answers == {}
    assert ws.agent_data["last_search"] == [{"id": "A"}]  # search results are not call-specific
    assert ws.wps[0].name == "A work"  # a new call starts from the current work packages

    ws.agent_data["ideas"] = [{"title": "Idea for B"}]
    ws.wps = [WorkPackage(id=1, name="B work", start=1, end=6, lead=1)]
    switch_call(ws, "CALL-A")
    assert ws.agent_data["ideas"] == [{"title": "Idea for A"}]
    assert ws.agent_data["focus_idea"] == 0
    assert ws.key_answers == {"why": "my A answer"}
    assert ws.wps[0].name == "A work"
    assert ws.agent_data["by_call"]["CALL-B"]["ideas"] == [{"title": "Idea for B"}]


def test_switch_to_same_call_is_a_no_op():
    ws = _ws_with_results("CALL-A")
    assert switch_call(ws, "CALL-A") is False
    assert ws.agent_data["ideas"] == [{"title": "Idea for A"}]


def test_chat_threads_are_per_call():
    a, b = Workspace(id="w1", target="CALL-A"), Workspace(id="w1", target="CALL-B")
    assert actions.thread_for(a, "chat_sea") != actions.thread_for(b, "chat_sea")
    assert actions.thread_for(a, "chat_pm").endswith(":CALL-A")


@pytest_asyncio.fixture
async def client(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_patch_target_switches_call(client):
    from app.db import repositories as repo

    ws = (await client.post("/api/workspaces")).json()
    stored = await repo.get_workspace(ws["id"])
    stored.agent_data = {"ideas": [{"title": "general idea"}], "impact_plan": {"o": 1}}
    stored.key_answers = {"why": "general why"}
    await repo.save_workspace(stored)

    new = (await client.patch(f"/api/workspaces/{ws['id']}", json={"target": "gen-IA"})).json()
    assert new["target"] == "gen-IA"
    assert "ideas" not in new["agent_data"] and new["key_answers"] == {}

    back = (await client.patch(f"/api/workspaces/{ws['id']}", json={"target": "gen-RIA"})).json()
    assert back["agent_data"]["ideas"] == [{"title": "general idea"}]
    assert back["key_answers"] == {"why": "general why"}


async def test_memories_are_per_call(client):
    from app.db.database import resolve_database_url
    from app.graphs import runtime
    from app.tools.agent_tools import memories_for

    await runtime.init_runtime(resolve_database_url())
    ws = (await client.post("/api/workspaces")).json()
    ns = ("workspace", ws["id"], "memories")
    store = runtime.store()
    await store.aput(ns, "m1", {"fact": "about A", "call": "CALL-A"})
    await store.aput(ns, "m2", {"fact": "about B", "call": "CALL-B"})
    await store.aput(ns, "m3", {"fact": "for every call", "call": ""})
    await store.aput(ns, "m4", {"fact": "older fact without a call"})
    facts = {m["fact"] for m in await memories_for(ws["id"], "CALL-A")}
    assert facts == {"about A", "for every call", "older fact without a call"}


async def test_knowledge_search_keeps_only_the_current_call(clean_db, llm_on, monkeypatch):
    from app import rag
    from app.rag import DocIn, add_documents, search_knowledge

    async def fake_embed(texts, *a, **k):
        from app.llm import Usage

        return [[0.1] * 1536 for _ in texts], Usage()

    monkeypatch.setattr(rag, "embed_texts", fake_embed)
    await add_documents(
        [
            DocIn(source="call", ref="CALL-A", title="A scope", text="hospital sepsis prediction"),
            DocIn(
                source="call", ref="CALL-B", title="B scope", text="hospital sepsis prediction grid"
            ),
            DocIn(source="paper", ref="P1", title="Paper", text="hospital sepsis prediction study"),
        ]
    )
    hits, _ = await search_knowledge("hospital sepsis prediction", "", call_id="CALL-A")
    refs = {h.ref for h in hits}
    assert "CALL-A" in refs and "P1" in refs and "CALL-B" not in refs
    hits, _ = await search_knowledge("hospital sepsis prediction", "", call_id="")
    assert all(h.source != "call" for h in hits)


def test_empty_call_is_not_shelved():
    ws = Workspace(id="w1", target="gen-RIA")
    switch_call(ws, "CALL-A")
    assert ws.agent_data.get("by_call", {}) == {}
