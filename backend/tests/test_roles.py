"""Ticket 08: Workspace roles (owner, editor, viewer) and members, through the HTTP API."""

import asyncio

import httpx
import pytest
import pytest_asyncio

from app.api.main import app
from app.db import repositories as repo
from app.db.database import resolve_database_url
from app.domain.accounts import check_member_change, role_allows
from app.errors import ForbiddenError, UserInputError
from app.graphs import runtime
from tests.test_accounts import call, fill, register, workspace_routes

VIEWER_REFUSED = {
    "error": "forbidden",
    "message": "Viewers can read this Workspace but cannot change it or run agent Actions.",
}
OWNER_ONLY = {
    "error": "forbidden",
    "message": "Only an owner can manage the members of this Workspace.",
}


@pytest_asyncio.fixture
async def team(clean_db):
    """An owner's Workspace with an editor and a viewer added by email."""
    await runtime.init_runtime(resolve_database_url())  # the chat routes read run history
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as owner,
        httpx.AsyncClient(transport=transport, base_url="http://test") as editor,
        httpx.AsyncClient(transport=transport, base_url="http://test") as viewer,
    ):
        await register(owner, "owner@example.com")
        await register(editor, "editor@example.com")
        await register(viewer, "viewer@example.com")
        ws_id = (await owner.post("/api/workspaces", json={})).json()["id"]
        for email, role in (("editor@example.com", "editor"), ("viewer@example.com", "viewer")):
            resp = await owner.post(
                f"/api/workspaces/{ws_id}/members", json={"email": email, "role": role}
            )
            assert resp.status_code == 200, resp.text
        yield owner, editor, viewer, ws_id


def owner_route(method: str, path: str) -> bool:
    """Members and share links are managed by owners (tested below and in test_share_tokens);
    so are tracing and deleting the Workspace (test_privacy)."""
    if "/members" in path or "/share-links" in path:
        return True
    changes_privacy = method == "PUT" and path.endswith("/privacy")
    deletes = method == "DELETE" and path == "/api/workspaces/{workspace_id}"
    return changes_privacy or deletes


async def test_a_viewer_reads_but_cannot_write_or_run_an_action(team):
    owner, _, viewer, ws_id = team
    for method, path in workspace_routes():
        if owner_route(method, path):
            continue  # members are managed by owners (tested below)
        resp = await call(viewer, method, fill(path, ws_id))
        if method == "GET":
            assert resp.status_code != 403, (method, path, resp.text)
        else:
            assert resp.status_code == 403, (method, path, resp.text)
            assert resp.json() == VIEWER_REFUSED, (method, path)
    # nothing changed: the rename was refused
    resp = await viewer.patch(f"/api/workspaces/{ws_id}", json={"name": "Hijacked"})
    assert resp.status_code == 403
    assert (await owner.get(f"/api/workspaces/{ws_id}")).json()["name"] == "Workspace 1"


async def test_an_editor_writes_and_runs_actions(team):
    owner, editor, _, ws_id = team
    resp = await editor.patch(f"/api/workspaces/{ws_id}", json={"name": "Wind pilots"})
    assert resp.status_code == 200
    assert (await owner.get(f"/api/workspaces/{ws_id}")).json()["name"] == "Wind pilots"
    for method, path in workspace_routes():
        if owner_route(method, path):
            continue
        resp = await call(editor, method, fill(path, ws_id))
        assert resp.status_code != 403, (method, path, resp.text)


async def test_the_workspace_menu_shows_each_members_role(team):
    _, editor, viewer, ws_id = team
    assert [(w["id"], w["role"]) for w in (await editor.get("/api/workspaces")).json()] == [
        (ws_id, "editor")
    ]
    assert [(w["id"], w["role"]) for w in (await viewer.get("/api/workspaces")).json()] == [
        (ws_id, "viewer")
    ]


async def members(client: httpx.AsyncClient, ws_id: str) -> dict:
    resp = await client.get(f"/api/workspaces/{ws_id}/members")
    assert resp.status_code == 200, resp.text
    return resp.json()


def roles(view: dict) -> dict[str, str]:
    return {m["email"]: m["role"] for m in view["members"]}


async def user_id(client: httpx.AsyncClient, ws_id: str, email: str) -> str:
    return next(
        m["user_id"] for m in (await members(client, ws_id))["members"] if m["email"] == email
    )


async def test_every_member_sees_the_members_and_their_own_role(team):
    owner, editor, viewer, ws_id = team
    expected = {"owner@example.com": "owner", "editor@example.com": "editor",
                "viewer@example.com": "viewer"}  # fmt: skip
    for client, role in ((owner, "owner"), (editor, "editor"), (viewer, "viewer")):
        view = await members(client, ws_id)
        assert roles(view) == expected
        assert view["role"] == role
    assert [m["email"] for m in (await members(viewer, ws_id))["members"]] == [
        "owner@example.com", "editor@example.com", "viewer@example.com"
    ]  # fmt: skip


async def test_only_an_owner_changes_roles_adds_or_removes_members(team):
    owner, editor, viewer, ws_id = team
    viewer_id = await user_id(owner, ws_id, "viewer@example.com")
    for client in (editor, viewer):
        for method, path, body in (
            ("PATCH", f"/api/workspaces/{ws_id}/members/{viewer_id}", {"role": "owner"}),
            ("POST", f"/api/workspaces/{ws_id}/members", {"email": "x@ex.com", "role": "owner"}),
        ):  # fmt: skip
            resp = await client.request(method, path, json=body)
            assert resp.status_code == 403, (method, resp.text)
            assert resp.json() == OWNER_ONLY
    resp = await editor.delete(f"/api/workspaces/{ws_id}/members/{viewer_id}")
    assert resp.json() == OWNER_ONLY
    assert roles(await members(owner, ws_id))["viewer@example.com"] == "viewer"

    # the owner promotes the viewer to editor: they can write now
    resp = await owner.patch(
        f"/api/workspaces/{ws_id}/members/{viewer_id}", json={"role": "editor"}
    )
    assert roles(resp.json())["viewer@example.com"] == "editor"
    assert (
        await viewer.patch(f"/api/workspaces/{ws_id}", json={"name": "Now mine"})
    ).status_code == 200

    # the owner removes them: they lose access at once
    resp = await owner.delete(f"/api/workspaces/{ws_id}/members/{viewer_id}")
    assert "viewer@example.com" not in roles(resp.json())
    assert (await viewer.get(f"/api/workspaces/{ws_id}")).status_code == 403
    assert (await viewer.get("/api/workspaces")).json() == []


async def test_the_last_owner_cannot_be_removed_or_demoted(team):
    owner, editor, _, ws_id = team
    owner_id = await user_id(owner, ws_id, "owner@example.com")
    last_owner = {
        "error": "user_input_error",
        "message": "A Workspace needs at least one owner. Make another member an owner first.",
        "field": "role",
    }
    for method, body in (("PATCH", {"role": "editor"}), ("DELETE", None)):
        resp = await owner.request(method, f"/api/workspaces/{ws_id}/members/{owner_id}", json=body)
        assert resp.status_code == 422
        assert resp.json() == last_owner
    assert roles(await members(owner, ws_id))["owner@example.com"] == "owner"

    # with a second owner, the first may step down
    editor_id = await user_id(owner, ws_id, "editor@example.com")
    await owner.patch(f"/api/workspaces/{ws_id}/members/{editor_id}", json={"role": "owner"})
    resp = await owner.patch(f"/api/workspaces/{ws_id}/members/{owner_id}", json={"role": "viewer"})
    assert roles(resp.json())["owner@example.com"] == "viewer"
    assert (
        await owner.patch(f"/api/workspaces/{ws_id}", json={"name": "x"})
    ).json() == VIEWER_REFUSED
    # the new owner is now the last one
    resp = await editor.delete(f"/api/workspaces/{ws_id}/members/{editor_id}")
    assert resp.json() == last_owner


async def test_any_member_may_leave(team):
    owner, editor, viewer, ws_id = team
    for client, email in ((viewer, "viewer@example.com"), (editor, "editor@example.com")):
        me = await user_id(client, ws_id, email)
        assert (await client.delete(f"/api/workspaces/{ws_id}/members/{me}")).status_code == 200
        assert (await client.get(f"/api/workspaces/{ws_id}")).status_code == 403
    assert roles(await members(owner, ws_id)) == {"owner@example.com": "owner"}


async def test_adding_by_email_needs_an_account_and_a_new_member(team):
    owner, _, _, ws_id = team
    path = f"/api/workspaces/{ws_id}/members"
    resp = await owner.post(path, json={"email": "nobody@example.com", "role": "editor"})
    assert resp.status_code == 422
    assert (
        resp.json()["message"] == "No account uses this email. Ask them to create an account first."
    )
    resp = await owner.post(path, json={"email": " Viewer@Example.com", "role": "owner"})
    assert (
        resp.json()["message"] == "This person is already a member. Change their role in the list."
    )
    assert roles(await members(owner, ws_id))["viewer@example.com"] == "viewer"  # role unchanged
    resp = await owner.post(path, json={"email": "editor@example.com", "role": "admin"})
    assert resp.status_code == 422


# --- C24: overlapping saves --------------------------------------------------------------


@pytest.fixture
def reads_overlap(monkeypatch):
    """Hold each Workspace read until two requests have read it, so their saves overlap."""
    read = repo.get_workspace
    both_read = asyncio.Event()
    readers = 0

    async def get_workspace_then_wait(workspace_id: str):
        nonlocal readers
        ws = await read(workspace_id)
        readers += 1
        if readers == 2:
            both_read.set()
        await asyncio.wait_for(both_read.wait(), 5)
        return ws

    monkeypatch.setattr(repo, "get_workspace", get_workspace_then_wait)  # undone after the test


async def test_two_overlapping_saves_of_different_keys_keep_both_edits(team, reads_overlap):
    owner, editor, _, ws_id = team
    partners = [
        {"id": 1, "name": "Uni A", "country": "BE", "status": "MS", "type": "HE", "gep": True}
    ]
    a, b = await asyncio.gather(
        owner.patch(f"/api/workspaces/{ws_id}", json={"name": "Wind pilots"}),
        editor.patch(f"/api/workspaces/{ws_id}", json={"partners": partners}),
    )
    assert (a.status_code, b.status_code) == (200, 200)
    saved = (await owner.get(f"/api/workspaces/{ws_id}")).json()
    assert saved["name"] == "Wind pilots"
    assert [p["name"] for p in saved["partners"]] == ["Uni A"]


async def test_an_agent_data_edit_and_a_workspace_edit_at_once_keep_both(team, reads_overlap):
    owner, _, _, ws_id = team
    a, b = await asyncio.gather(
        owner.patch(f"/api/workspaces/{ws_id}", json={"pubs": "Our 2025 paper"}),
        owner.patch(
            f"/api/workspaces/{ws_id}/agent-data", json={"kq_answers": {"q1": "Wind twins"}}
        ),
    )
    assert (a.status_code, b.status_code) == (200, 200), (a.text, b.text)
    saved = (await owner.get(f"/api/workspaces/{ws_id}")).json()
    assert saved["pubs"] == "Our 2025 paper"
    agent_data = (await owner.get(f"/api/workspaces/{ws_id}/agent-data")).json()
    assert agent_data["kq_answers"] == {"q1": "Wind twins"}


# --- the role rules themselves -------------------------------------------------------------


def test_each_role_may_do_what_the_roles_below_it_may_do():
    allowed = {(r, m) for r in ("owner", "editor", "viewer") for m in ("owner", "editor", "viewer")
               if role_allows(r, m)}  # fmt: skip
    assert allowed == {
        ("owner", "owner"), ("owner", "editor"), ("owner", "viewer"),
        ("editor", "editor"), ("editor", "viewer"), ("viewer", "viewer"),
    }  # fmt: skip


def test_a_workspace_always_keeps_an_owner():
    one_owner = {"a": "owner", "b": "editor"}
    for new_role in ("editor", "viewer", None):
        with pytest.raises(UserInputError, match="at least one owner"):
            check_member_change(one_owner, "a", "a", new_role)
    check_member_change(one_owner, "a", "a", "owner")  # no change
    check_member_change(one_owner, "a", "b", None)  # others may go
    check_member_change({"a": "owner", "b": "owner"}, "a", "a", None)  # another owner stays
    with pytest.raises(UserInputError, match="not a member"):
        check_member_change(one_owner, "a", "c", "viewer")


def test_only_owners_manage_members_but_anyone_may_leave():
    team = {"o": "owner", "e": "editor", "v": "viewer"}
    with pytest.raises(ForbiddenError, match="Only an owner"):
        check_member_change(team, "e", "v", "editor")
    with pytest.raises(ForbiddenError, match="Only an owner"):
        check_member_change(team, "e", "v", None)
    with pytest.raises(ForbiddenError, match="not a member"):  # removed meanwhile
        check_member_change(team, "x", "v", None)
    check_member_change(team, "v", "v", None)  # leaving
    with pytest.raises(ForbiddenError):  # but not promoting oneself
        check_member_change(team, "v", "v", "owner")


async def test_a_viewers_read_extracts_a_call_only_with_the_default_model(
    team, llm_on, monkeypatch
):
    """C29: a viewer's first read of a call may start the paid extraction, but never with a
    model of the viewer's choice; the extraction is logged as the Workspace's usage."""
    from app.agents import call_brief, call_rules
    from app.agents.call_rules import ExtractedConditions
    from app.agents.schemas import CallBrief
    from app.llm import Usage
    from tests.test_search_and_rules import make_call

    EMPTY_BRIEF = CallBrief.model_validate({f: [] for f in CallBrief.model_fields})

    async def extract(schema, system, user, model_key=None, **kwargs):
        empty = ExtractedConditions(conditions=[]) if schema is ExtractedConditions else EMPTY_BRIEF
        return empty, Usage(input_tokens=100, output_tokens=10, cost_usd=0.001)

    monkeypatch.setattr(call_rules, "structured_call", extract)
    monkeypatch.setattr(call_brief, "structured_call", extract)
    owner, _, viewer, ws_id = team
    await repo.upsert_calls([make_call("T9", "Grid topic", conditions="Three partners.")])
    assert (await owner.patch(f"/api/workspaces/{ws_id}", json={"target": "T9"})).status_code == 200

    for path in ("eligibility", "call-brief"):
        r = await viewer.get(f"/api/workspaces/{ws_id}/{path}?model=claude-haiku-5.5")
        assert r.status_code == 200, r.text

    usage = (await owner.get(f"/api/workspaces/{ws_id}/usage")).json()
    assert list(usage["by_model"]) == ["gpt-6-luna"] and usage["actions"] == 2
