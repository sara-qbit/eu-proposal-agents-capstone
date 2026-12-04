"""Ticket 07: accounts, sessions and Workspace membership, through the HTTP API."""

import httpx
import pytest
import pytest_asyncio

from app.api.main import app

PASSWORD = "correct horse battery"


@pytest_asyncio.fixture
async def anon(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def invite(offline_settings):
    offline_settings.invite_code = "demo-2026"
    yield "demo-2026"
    offline_settings.invite_code = ""


async def test_registering_without_a_valid_invite_code_is_refused(anon, invite):
    for code in ("", "wrong"):
        resp = await anon.post(
            "/api/auth/register",
            json={"email": "ana@example.com", "password": PASSWORD, "invite_code": code},
        )
        assert resp.status_code == 422
        assert resp.json() == {
            "error": "user_input_error",
            "message": "This invite code is not valid.",
            "field": "invite_code",
        }
    ok = await anon.post(
        "/api/auth/register",
        json={"email": "ana@example.com", "password": PASSWORD, "invite_code": invite},
    )
    assert ok.status_code == 200
    assert ok.json() == {"email": "ana@example.com"}


async def register(client: httpx.AsyncClient, email: str = "ana@example.com") -> None:
    resp = await client.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    assert resp.status_code == 200, resp.text


async def test_passwords_are_stored_only_as_an_adaptive_hash(anon, clean_db):
    await register(anon, "Ana@Example.com ")
    async with clean_db.connection() as conn:
        cur = await conn.execute("SELECT email, password_hash FROM users")
        rows = await cur.fetchall()
    assert len(rows) == 1
    email, stored = rows[0]
    assert email == "ana@example.com"
    assert stored.startswith("$argon2id$")
    assert PASSWORD not in stored
    # the session cookie is not stored either, only its digest
    token = anon.cookies["eu_session"]
    async with clean_db.connection() as conn:
        cur = await conn.execute("SELECT token_hash FROM sessions")
        assert [r[0] for r in await cur.fetchall()] != [token]
    # and the hash still lets the user sign in (any email case)
    anon.cookies.clear()
    resp = await anon.post(
        "/api/auth/sign-in", json={"email": "ANA@example.com", "password": PASSWORD}
    )
    assert resp.status_code == 200
    assert (await anon.get("/api/auth/me")).json() == {"email": "ana@example.com"}


async def test_wrong_password_or_unknown_email_is_refused_with_one_message(anon):
    await register(anon)
    anon.cookies.clear()
    for email, password in (("ana@example.com", "wrong password!"), ("bo@example.com", PASSWORD)):
        resp = await anon.post("/api/auth/sign-in", json={"email": email, "password": password})
        assert resp.status_code == 401
        assert resp.json() == {
            "error": "not_signed_in",
            "message": "The email or password is wrong.",
        }
    assert "eu_session" not in anon.cookies


async def test_a_second_account_with_the_same_email_is_refused_without_saying_why(anon):
    await register(anon)
    resp = await anon.post(
        "/api/auth/register", json={"email": "ana@example.com", "password": PASSWORD + "x"}
    )
    assert resp.status_code == 422
    assert resp.json()["message"] == "This account could not be created."


async def test_short_password_and_bad_email_are_refused(anon):
    short = await anon.post(
        "/api/auth/register", json={"email": "ana@example.com", "password": "short"}
    )
    assert short.json()["message"] == "The password needs 12 to 128 characters."
    bad = await anon.post("/api/auth/register", json={"email": "ana", "password": PASSWORD})
    assert bad.json()["message"] == "Enter a valid email address."


def workspace_routes() -> list[tuple[str, str]]:
    """(method, path) of every Workspace route, with sample values for the other path parts."""
    # read from the OpenAPI schema: `app.routes` hides the routes of included routers
    # (members, share links) behind one entry without a path
    return [
        (method.upper(), path)
        for path, operations in app.openapi()["paths"].items()
        if "{workspace_id}" in path
        for method in sorted(operations)
    ]


def fill(path: str, ws_id: str) -> str:
    return (
        path.replace("{workspace_id}", ws_id)
        .replace("{action}", "sea")
        .replace("{thread_id}", "t1")
        .replace("{agent}", "sea")
        .replace("{item_id}", "i1")
        .replace("{memory_id}", "m1")
        .replace("{user_id}", "u1")
        .replace("{link_id}", "l1")
    )


BODIES = {"POST": {"model": None, "value": {}, "name": "x", "kind": "project"}, "PATCH": {}}


async def call(client: httpx.AsyncClient, method: str, path: str) -> httpx.Response:
    return await client.request(method, path, json=BODIES.get(method))


@pytest_asyncio.fixture
async def owner_and_stranger(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with (
        httpx.AsyncClient(transport=transport, base_url="http://test") as owner,
        httpx.AsyncClient(transport=transport, base_url="http://test") as stranger,
    ):
        await register(owner, "owner@example.com")
        await register(stranger, "stranger@example.com")
        ws = (await owner.post("/api/workspaces", json={})).json()
        yield owner, stranger, ws["id"]


async def test_the_route_list_covers_read_write_and_actions():
    methods = {m for m, _ in workspace_routes()}
    paths = {p for _, p in workspace_routes()}
    assert {"GET", "PATCH", "POST", "DELETE"} <= methods
    assert "/api/workspaces/{workspace_id}/actions/{action}" in paths
    # routes from included routers count too
    assert "/api/workspaces/{workspace_id}/members/{user_id}" in paths
    assert "/api/workspaces/{workspace_id}/share-links/{link_id}" in paths


async def test_signed_out_requests_get_401(owner_and_stranger, anon):
    _, _, ws_id = owner_and_stranger
    for method, path in workspace_routes() + [
        ("GET", "/api/workspaces"),
        ("POST", "/api/workspaces"),
    ]:  # noqa: E501
        resp = await call(anon, method, fill(path, ws_id))
        assert resp.status_code == 401, (method, path, resp.text)
        assert resp.json() == {"error": "not_signed_in", "message": "Please sign in."}


async def test_a_non_member_gets_403_on_read_write_and_actions(owner_and_stranger):
    owner, stranger, ws_id = owner_and_stranger
    for method, path in workspace_routes():
        resp = await call(stranger, method, fill(path, ws_id))
        assert resp.status_code == 403, (method, path, resp.text)
        assert resp.json() == {
            "error": "forbidden",
            "message": "You are not a member of this Workspace.",
        }
    # the owner still sees it unchanged; an unknown ID looks the same as a foreign one
    assert (await owner.get(f"/api/workspaces/{ws_id}")).json()["name"] == "Workspace 1"
    assert (await stranger.get("/api/workspaces/doesnotexist")).status_code == 403


async def test_a_workspace_without_members_stays_closed(owner_and_stranger):
    """Workspaces from before accounts have no member: an old ?ws= ID opens nothing."""
    from app.db import repositories as repo

    owner, _, _ = owner_and_stranger
    old = await repo.create_workspace()
    assert (await owner.get(f"/api/workspaces/{old.id}")).status_code == 403


async def test_sign_out_ends_the_session_on_the_server(owner_and_stranger):
    owner, _, ws_id = owner_and_stranger
    token = owner.cookies["eu_session"]
    assert (await owner.post("/api/auth/sign-out")).status_code == 200
    # even a copy of the old cookie no longer works
    owner.cookies.set("eu_session", token)
    assert (await owner.get(f"/api/workspaces/{ws_id}")).status_code == 401


async def test_my_workspaces_newest_opened_first_with_typed_names(owner_and_stranger):
    owner, stranger, first = owner_and_stranger
    second = (await owner.post("/api/workspaces", json={"name": " Grid pilots "})).json()
    assert second["name"] == "Grid pilots"
    await owner.get(f"/api/workspaces/{second['id']}")
    listed = (await owner.get("/api/workspaces")).json()
    assert [(w["id"], w["name"], w["role"]) for w in listed] == [
        (second["id"], "Grid pilots", "owner"),
        (first, "Workspace 1", "owner"),
    ]
    await owner.get(f"/api/workspaces/{first}")
    assert (await owner.get("/api/workspaces")).json()[0]["id"] == first
    assert (await stranger.get("/api/workspaces")).json() == []
    renamed = await owner.patch(f"/api/workspaces/{first}", json={"name": "Wind"})
    assert renamed.json()["name"] == "Wind"


async def test_signing_in_again_ends_the_old_session_of_this_browser(owner_and_stranger):
    owner, _, ws_id = owner_and_stranger
    old = owner.cookies["eu_session"]
    resp = await owner.post(
        "/api/auth/sign-in", json={"email": "owner@example.com", "password": PASSWORD}
    )
    assert resp.status_code == 200 and owner.cookies["eu_session"] != old
    assert (await owner.get(f"/api/workspaces/{ws_id}")).status_code == 200
    owner.cookies.set("eu_session", old)
    assert (await owner.get(f"/api/workspaces/{ws_id}")).status_code == 401


async def test_password_length_limits_share_one_message(anon):
    for password in ("short", "x" * 129):
        resp = await anon.post(
            "/api/auth/register", json={"email": "ana@example.com", "password": password}
        )
        assert resp.json()["message"] == "The password needs 12 to 128 characters."
