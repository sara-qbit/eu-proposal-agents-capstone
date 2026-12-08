"""Ticket 09: share tokens (links), through the HTTP API, and their pure rules."""

import asyncio
import hashlib
from datetime import UTC, datetime, timedelta

import httpx
import pytest
import pytest_asyncio

from app.api.main import app
from app.domain.accounts import share_expiry, share_usable
from app.errors import OWNER_ONLY, UserInputError
from tests.test_accounts import register

INVALID = {
    "error": "forbidden",
    "message": "This share link is not valid. It may have expired or been revoked.",
}


@pytest_asyncio.fixture
async def owner_and_guest(clean_db):
    """An owner with a Workspace, and a signed-in guest who is not a member yet."""
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as owner,
        httpx.AsyncClient(transport=transport, base_url="http://test") as guest,
    ):
        await register(owner, "owner@example.com")
        await register(guest, "guest@example.com")
        ws_id = (await owner.post("/api/workspaces", json={})).json()["id"]
        yield owner, guest, ws_id


async def share(owner: httpx.AsyncClient, ws_id: str, role: str = "viewer", days: int = 7) -> dict:
    resp = await owner.post(
        f"/api/workspaces/{ws_id}/share-links", json={"role": role, "days": days}
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


async def join(client: httpx.AsyncClient, token: str) -> httpx.Response:
    return await client.post("/api/share-links/join", json={"token": token})


async def test_a_guest_joins_with_the_links_role(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id, "viewer")
    assert link["role"] == "viewer"
    resp = await join(guest, link["token"])
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"workspace_id": ws_id, "role": "viewer"}
    # a viewer reads but cannot write
    assert (await guest.get(f"/api/workspaces/{ws_id}")).status_code == 200
    assert (await guest.patch(f"/api/workspaces/{ws_id}", json={"name": "x"})).status_code == 403
    assert [(w["id"], w["role"]) for w in (await guest.get("/api/workspaces")).json()] == [
        (ws_id, "viewer")
    ]


async def test_a_revoked_link_is_refused_and_the_owner_sees_it_revoked(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id)
    resp = await owner.delete(f"/api/workspaces/{ws_id}/share-links/{link['id']}")
    assert resp.status_code == 200, resp.text
    assert [(x["id"], x["revoked"]) for x in resp.json()] == [(link["id"], True)]
    resp = await join(guest, link["token"])
    assert resp.status_code == 403
    assert resp.json() == INVALID
    assert (await guest.get(f"/api/workspaces/{ws_id}")).status_code == 403


async def test_an_expired_link_is_refused(owner_and_guest, clean_db):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id, days=1)
    async with clean_db.connection() as conn:  # a day later
        await conn.execute("UPDATE share_tokens SET expires_at = now() - interval '1 second'")
    assert (await join(guest, link["token"])).json() == INVALID
    assert (await guest.get(f"/api/workspaces/{ws_id}")).status_code == 403


async def test_an_unknown_or_empty_token_is_refused(owner_and_guest):
    _, guest, _ = owner_and_guest
    for token in ("", "not-a-token", "x" * 5000):
        assert (await join(guest, token)).json() == INVALID


async def test_joining_needs_a_signed_in_user(owner_and_guest):
    owner, _, ws_id = owner_and_guest
    link = await share(owner, ws_id)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as anon:
        assert (await join(anon, link["token"])).status_code == 401


async def test_a_link_grants_its_role_in_its_workspace_only(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    other_ws = (await owner.post("/api/workspaces", json={})).json()["id"]
    link = await share(owner, ws_id, "viewer")
    assert (await join(guest, link["token"])).status_code == 200
    # nothing more than viewer, and nothing in the owner's other Workspace
    assert (await guest.patch(f"/api/workspaces/{ws_id}", json={"name": "x"})).status_code == 403
    assert (await guest.get(f"/api/workspaces/{ws_id}/members")).json()["role"] == "viewer"
    assert (await guest.get(f"/api/workspaces/{other_ws}")).status_code == 403
    assert [w["id"] for w in (await guest.get("/api/workspaces")).json()] == [ws_id]


async def test_an_editor_link_lets_the_guest_write(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id, "editor")
    assert (await join(guest, link["token"])).json()["role"] == "editor"
    assert (await guest.patch(f"/api/workspaces/{ws_id}", json={"name": "x"})).status_code == 200


async def test_a_link_cannot_grant_owner_or_an_unoffered_length(owner_and_guest):
    owner, _, ws_id = owner_and_guest
    path = f"/api/workspaces/{ws_id}/share-links"
    assert (await owner.post(path, json={"role": "owner", "days": 7})).status_code == 422
    resp = await owner.post(path, json={"role": "viewer", "days": 365})
    assert resp.status_code == 422
    assert resp.json()["message"] == "A share link lasts 1, 7 or 30 days."
    assert (await owner.get(path)).json() == []


async def test_a_link_raises_a_role_but_never_lowers_it(owner_and_guest):
    owner, guest, ws_id = owner_and_guest

    async def joined_role(client: httpx.AsyncClient, role: str) -> str:
        return (await join(client, (await share(owner, ws_id, role))["token"])).json()["role"]

    assert await joined_role(guest, "viewer") == "viewer"
    assert await joined_role(guest, "editor") == "editor"
    assert await joined_role(guest, "viewer") == "editor"
    assert await joined_role(owner, "viewer") == "owner"  # the owner opening their own link


async def test_two_links_opened_at_once_keep_the_higher_role(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    editor_link = await share(owner, ws_id, "editor")
    viewer_link = await share(owner, ws_id, "viewer")
    answers = await asyncio.gather(
        *[join(guest, link["token"]) for link in (viewer_link, editor_link) * 3]
    )
    assert all(a.status_code == 200 for a in answers)
    assert (await guest.get(f"/api/workspaces/{ws_id}/members")).json()["role"] == "editor"


async def test_a_link_works_for_many_people_until_it_expires(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as third:
        await register(third, "third@example.com")
        assert (await join(guest, link["token"])).status_code == 200
        assert (await join(third, link["token"])).status_code == 200
    view = (await owner.get(f"/api/workspaces/{ws_id}/members")).json()
    assert [m["email"] for m in view["members"]] == [
        "owner@example.com", "guest@example.com", "third@example.com"
    ]  # fmt: skip


async def test_tokens_are_stored_only_hashed_and_never_listed(owner_and_guest, clean_db):
    owner, _, ws_id = owner_and_guest
    link = await share(owner, ws_id)
    async with clean_db.connection() as conn:
        cur = await conn.execute("SELECT * FROM share_tokens")
        rows = await cur.fetchall()
    assert len(rows) == 1
    assert link["token"] not in str(rows)
    assert hashlib.sha256(link["token"].encode()).hexdigest() in rows[0]
    listed = (await owner.get(f"/api/workspaces/{ws_id}/share-links")).json()
    assert [x["id"] for x in listed] == [link["id"]]
    assert "token" not in listed[0]
    assert listed[0]["created_by"] == "owner@example.com"


async def test_only_an_owner_sees_creates_or_revokes_links(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    link = await share(owner, ws_id)
    await join(guest, (await share(owner, ws_id, "editor"))["token"])
    path = f"/api/workspaces/{ws_id}/share-links"
    for method, url, body in (
        ("GET", path, None),
        ("POST", path, {"role": "editor", "days": 7}),
        ("DELETE", f"{path}/{link['id']}", None),
    ):
        resp = await guest.request(method, url, json=body)
        assert resp.status_code == 403, (method, resp.text)
        assert resp.json()["message"] == OWNER_ONLY
    assert not any(x["revoked"] for x in (await owner.get(path)).json())


async def test_a_link_of_another_workspace_cannot_be_revoked_from_this_one(owner_and_guest):
    owner, guest, ws_id = owner_and_guest
    other_ws = (await owner.post("/api/workspaces", json={})).json()["id"]
    link = await share(owner, other_ws)
    resp = await owner.delete(f"/api/workspaces/{ws_id}/share-links/{link['id']}")
    assert resp.status_code == 422
    assert (await join(guest, link["token"])).status_code == 200


# --- pure rules -----------------------------------------------------------------------------

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)


def test_a_link_lasts_one_of_the_offered_lengths():
    assert share_expiry(7, NOW) == datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    assert share_expiry(1, NOW) == datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
    for days in (0, 2, 31, -1):
        with pytest.raises(UserInputError):
            share_expiry(days, NOW)


def test_a_link_is_usable_until_it_expires_or_is_revoked():
    later = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)
    assert share_usable(later, False, NOW)
    assert not share_usable(later, True, NOW)
    assert not share_usable(NOW, False, NOW)  # the moment of expiry is already too late
    assert not share_usable(NOW - timedelta(seconds=1), False, NOW)


async def test_the_offered_link_lengths_come_from_the_backend(clean_db):
    """C34: the page builds its expiry select from these, so it never offers a refused length."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as anon:
        r = await anon.get("/api/share-links/options")
    assert r.status_code == 200
    assert r.json() == {"days": [1, 7, 30], "default": 7}
