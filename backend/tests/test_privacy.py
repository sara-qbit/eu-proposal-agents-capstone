"""Ticket 10: privacy. LangSmith tracing is opt-in per Workspace and redacted; an owner deletes a
Workspace with all its data. Tested through the API, and the redaction rule directly."""

import asyncio

import pytest_asyncio
from langchain_core.tracers.langchain import wait_for_all_tracers
from langsmith import Client

from app import tracing
from app.graphs import runtime
from app.tracing import REDACTED, redact
from tests.conftest import signed_in_client
from tests.test_safeguards import ToolHungryModel, new_workspace, run


def test_redaction_replaces_proposal_and_consortium_content():
    inputs = {
        "messages": [
            {"type": "human", "content": "Our idea: a solar-powered desalination pilot"},
            {
                "type": "ai",
                "content": "",
                "tool_calls": [
                    {"name": "search_knowledge", "args": {"query": "desalination"}, "id": "c1"}
                ],
            },
            {"type": "tool", "name": "search_knowledge", "tool_call_id": "c1", "content": "3 hits"},
        ],
        "partners": [{"id": 1, "name": "Uni Bremen", "country": "Germany", "type": "HE"}],
        "costs": {"1": {"personnel": 600000, "other": 80000}},
        "pager": {"title": "AquaSun", "parts": [{"heading": "Excellence", "paras": ["We will"]}]},
    }
    out = redact(inputs)
    text = repr(out)
    for secret in ("desalination", "Uni Bremen", "Germany", "HE", "600000", "AquaSun", "We will"):
        assert secret not in text, secret
    assert out["messages"][0] == {"type": "human", "content": REDACTED}
    assert out["partners"][0]["name"] == REDACTED
    assert out["costs"]["1"]["personnel"] == REDACTED
    # the mechanics stay: message kinds and which tool was called
    assert out["messages"][1]["tool_calls"][0]["name"] == "search_knowledge"
    assert out["messages"][1]["tool_calls"][0]["args"] == {"query": REDACTED}
    assert out["messages"][2]["name"] == "search_knowledge"


def test_redaction_keeps_model_tokens_and_cost():
    outputs = {
        "generations": [[{
            "text": "The consortium of Uni Bremen proposes AquaSun",
            "message": {
                "type": "ai",
                "content": "The consortium of Uni Bremen proposes AquaSun",
                "usage_metadata": {"input_tokens": 1200, "output_tokens": 300,
                                   "total_tokens": 1500},
                "response_metadata": {
                    "model_name": "openai/gpt-6-luna",
                    "finish_reason": "stop",
                    "token_usage": {"prompt_tokens": 1200, "completion_tokens": 300,
                                    "cost": 0.0021},
                },
            },
        }]],
        "llm_output": {"model_name": "openai/gpt-6-luna"},
    }  # fmt: skip
    out = redact(outputs)
    message = out["generations"][0][0]["message"]
    assert out["generations"][0][0]["text"] == REDACTED
    assert message["content"] == REDACTED
    assert message["usage_metadata"] == {
        "input_tokens": 1200, "output_tokens": 300, "total_tokens": 1500
    }  # fmt: skip
    assert message["response_metadata"] == {
        "model_name": "openai/gpt-6-luna",
        "finish_reason": "stop",
        "token_usage": {"prompt_tokens": 1200, "completion_tokens": 300, "cost": 0.0021},
    }
    assert out["llm_output"] == {"model_name": "openai/gpt-6-luna"}


def test_an_error_keeps_only_its_kind():
    error = "LLMOutputError('The idea for Uni Bremen could not be read')\n\nTraceback ..."
    assert redact({"error": error}) == {"error": f"LLMOutputError: {REDACTED}"}


def test_a_partner_type_is_hidden_and_a_nested_type_does_not_break_redaction():
    out = redact({"type": "HE", "schema": {"type": {"enum": ["HE"]}}})
    assert out == {"type": REDACTED, "schema": {"type": {"enum": [REDACTED]}}}


def test_a_budget_cost_is_hidden_while_the_models_cost_stays():
    out = redact({
        "subcontracts": [{"partner": 2, "task": "Pilot site survey", "cost": 50000}],
        "usage": {"input_tokens": 10, "output_tokens": 5, "cost_usd": 0.0001},
    })  # fmt: skip
    assert out["subcontracts"] == [{"partner": REDACTED, "task": REDACTED, "cost": REDACTED}]
    assert out["usage"] == {"input_tokens": 10, "output_tokens": 5, "cost_usd": 0.0001}


def test_run_metadata_keeps_only_the_mechanics():
    metadata = {
        "ls_model_name": "openai/gpt-6-luna",
        "ls_provider": "openai",
        "langgraph_node": "agent",
        "thread_id": "ab12:chat:sea:gen-RIA",
        "idea": "AquaSun",
    }
    assert redact(metadata) == {
        "ls_model_name": "openai/gpt-6-luna",
        "ls_provider": "openai",
        "langgraph_node": "agent",
        "thread_id": "ab12:chat:sea:gen-RIA",
        "idea": REDACTED,
    }


# --- tracing is opt-in per Workspace --------------------------------------------------------

SECRET = "AquaSun desalination pilot with Uni Bremen"


class CapturingClient(Client):
    """A LangSmith client that keeps the runs it would send, after its redaction, instead of
    sending them: the fake sits at the HTTP boundary to LangSmith, like recorded responses."""

    sent: list[dict] = []

    def _create_run(self, run_create: dict, **kwargs) -> None:
        self.sent.append(run_create)

    def _update_run(self, run_update: dict, **kwargs) -> None:
        self.sent.append(run_update)


@pytest_asyncio.fixture
async def langsmith(monkeypatch, offline_settings):
    """LangSmith configured on the server; the runs it would receive are kept."""
    CapturingClient.sent = []
    monkeypatch.setattr(tracing, "Client", CapturingClient)
    monkeypatch.setattr(offline_settings, "langsmith_api_key", "ls-test-key")
    monkeypatch.setattr(offline_settings, "langsmith_tracing", True)
    tracing.trace_client.cache_clear()
    yield CapturingClient.sent
    tracing.trace_client.cache_clear()


@pytest_asyncio.fixture
async def client(clean_db, llm_on, monkeypatch):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: ToolHungryModel())

    async def allowed(schema, system, user, model_key=None, **kwargs):
        from app.llm import Usage

        return schema(allowed=True, reason="on topic"), Usage()

    monkeypatch.setattr("app.agents.guard.structured_call", allowed)
    async with signed_in_client() as c:
        yield c


async def chat(client, ws_id: str) -> None:
    events = await run(client, ws_id, "chat_sea", message=SECRET)
    assert not [e for e in events if e["type"] == "error"], events
    wait_for_all_tracers()


async def test_tracing_is_off_by_default_and_nothing_is_sent(client, langsmith):
    ws = await new_workspace(client)
    resp = await client.get(f"/api/workspaces/{ws}/privacy")
    assert resp.json() == {"share_traces": False, "tracing_available": True}
    await chat(client, ws)
    assert langsmith == []


async def test_an_owner_turns_tracing_on_and_the_trace_is_redacted(client, langsmith):
    ws = await new_workspace(client)
    resp = await client.put(f"/api/workspaces/{ws}/privacy", json={"share_traces": True})
    assert resp.status_code == 200, resp.text
    assert resp.json()["share_traces"] is True
    await chat(client, ws)

    assert langsmith, "a trace was sent"
    sent = repr(langsmith)
    assert "AquaSun" not in sent and "Uni Bremen" not in sent
    assert "remember" in {r.get("name") for r in langsmith}  # the tool that ran is named


async def test_only_an_owner_changes_tracing(client, langsmith):
    ws = await new_workspace(client)
    link = (await client.post(f"/api/workspaces/{ws}/share-links",
                              json={"role": "editor", "days": 1})).json()  # fmt: skip
    async with signed_in_client() as editor:
        await editor.post("/api/share-links/join", json={"token": link["token"]})
        resp = await editor.put(f"/api/workspaces/{ws}/privacy", json={"share_traces": True})
        assert resp.status_code == 403
        assert (await editor.get(f"/api/workspaces/{ws}/privacy")).json()["share_traces"] is False


# --- an owner deletes a Workspace with all its data -----------------------------------------


@pytest_asyncio.fixture
def fake_embeddings(monkeypatch):
    from app import rag
    from app.llm import Usage

    async def fake_embed(texts, *a, **k):
        return [[0.1] * 1536 for _ in texts], Usage()

    monkeypatch.setattr(rag, "embed_texts", fake_embed)


async def leftovers(db, ws_id: str) -> dict[str, int]:
    """Rows anywhere in the database that still belong to the Workspace. Read from the database
    on purpose: once deleted, no API route can show what was left behind (spec: "delete removes
    ... its knowledge documents")."""
    counts = {}
    async with db.connection() as conn:
        for name, sql in {
            "workspace": "SELECT count(*) FROM workspaces WHERE id = %s",
            "memberships": "SELECT count(*) FROM memberships WHERE workspace_id = %s",
            "share_tokens": "SELECT count(*) FROM share_tokens WHERE workspace_id = %s",
            "documents": "SELECT count(*) FROM documents WHERE workspace_id = %s",
            "usage": "SELECT count(*) FROM usage_log WHERE workspace_id = %s",
            "store": "SELECT count(*) FROM store WHERE prefix LIKE 'workspace.' || %s || '.%%'",
            "checkpoints": "SELECT count(*) FROM checkpoints WHERE thread_id LIKE %s || ':%%'",
        }.items():
            counts[name] = (await (await conn.execute(sql, (ws_id,))).fetchone())[0]
    return counts


async def test_an_owner_deletes_a_workspace_and_all_its_data(client, clean_db, fake_embeddings):
    ws = await new_workspace(client)
    other = await new_workspace(client)
    await chat(client, ws)  # a chat (checkpoints) that remembers facts (Store)
    await client.patch(f"/api/workspaces/{ws}", json={"pubs": "Our 2024 paper on solar stills"})
    await client.post(f"/api/workspaces/{ws}/project-list", json={"name": "AI Act"})
    link = (await client.post(f"/api/workspaces/{ws}/share-links",
                              json={"role": "editor", "days": 7})).json()  # fmt: skip
    async with signed_in_client() as editor:
        await editor.post("/api/share-links/join", json={"token": link["token"]})
        before = await leftovers(clean_db, ws)
        assert all(before.values()), before  # every kind of data exists before

        refused = await editor.delete(f"/api/workspaces/{ws}")
        assert refused.status_code == 403
        assert refused.json()["message"] == "Only an owner can delete this Workspace."

        resp = await client.delete(f"/api/workspaces/{ws}")
        assert resp.status_code == 200, resp.text

        assert (await client.get(f"/api/workspaces/{ws}")).status_code == 403
        assert ws not in [w["id"] for w in (await editor.get("/api/workspaces")).json()]
        again = await editor.post("/api/share-links/join", json={"token": link["token"]})
        assert again.status_code == 403
    assert await leftovers(clean_db, ws) == dict.fromkeys(before, 0)
    assert [w["id"] for w in (await client.get("/api/workspaces")).json()] == [other]


async def test_a_save_that_overlaps_the_delete_does_not_bring_the_workspace_back(
    client, clean_db, monkeypatch
):
    from app.db import repositories as repo

    ws = await new_workspace(client)
    read, deleted = repo.get_workspace, asyncio.Event()
    calls = 0

    async def first_read_waits_for_the_delete(workspace_id: str):
        nonlocal calls
        calls += 1
        loaded = await read(workspace_id)
        if calls == 1:  # the rename read the Workspace; the delete happens before it saves
            await asyncio.wait_for(deleted.wait(), 5)
        return loaded

    monkeypatch.setattr(repo, "get_workspace", first_read_waits_for_the_delete)

    async def delete_then_release():
        while calls < 1:
            await asyncio.sleep(0.01)
        resp = await client.delete(f"/api/workspaces/{ws}")
        deleted.set()
        return resp

    rename, removal = await asyncio.gather(
        client.patch(f"/api/workspaces/{ws}", json={"name": "Too late"}), delete_then_release()
    )
    assert removal.status_code == 200, removal.text
    assert rename.status_code == 403
    assert rename.json()["message"] == "This Workspace was deleted."
    assert (await leftovers(clean_db, ws))["workspace"] == 0
