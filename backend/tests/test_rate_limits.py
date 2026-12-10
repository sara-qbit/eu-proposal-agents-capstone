"""Ticket 26: rate limits on the public demo (C25 sign-in and register, C30 add member by email,
C32 share-link joins)."""

from app.domain.rate_limit import SlidingWindow


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def test_a_key_is_refused_past_its_limit_until_the_window_has_passed():
    clock = Clock()
    window = SlidingWindow(limit=2, seconds=900, clock=clock)

    assert window.hit("ip-a") and window.hit("ip-a")
    assert not window.hit("ip-a")
    assert window.hit("ip-b")  # another key has its own count

    clock.now += 899
    assert not window.hit("ip-a")
    clock.now += 2  # the first two hits are now older than 15 minutes
    assert window.hit("ip-a")


def test_a_refused_hit_does_not_extend_the_wait():
    clock = Clock()
    window = SlidingWindow(limit=1, seconds=60, clock=clock)
    assert window.hit("k")
    for _ in range(5):
        clock.now += 10
        assert not window.hit("k")
    clock.now += 11  # 61 s after the only counted hit
    assert window.hit("k")


def test_count_only_records_hits_and_full_says_whether_a_key_is_at_its_limit():
    clock = Clock()
    window = SlidingWindow(limit=2, seconds=60, clock=clock)
    assert not window.full("a@example.com")
    window.record("a@example.com")
    window.record("a@example.com")
    assert window.full("a@example.com")
    clock.now += 61
    assert not window.full("a@example.com")


def test_addresses_not_seen_for_a_whole_window_are_forgotten():
    """Many one-off addresses (forged ones too) must not make the memory grow without end."""
    clock = Clock()
    window = SlidingWindow(limit=5, seconds=60, clock=clock, max_keys=3)
    for ip in ("a", "b", "c"):
        window.hit(ip)
    clock.now += 30
    window.hit("d")  # over max_keys, but a, b and c are still inside the window
    assert len(window) == 4
    clock.now += 31  # a, b and c are now older than the window; d is not
    window.hit("e")
    assert len(window) == 2


# --- through the HTTP API -----------------------------------------------------------------

import httpx  # noqa: E402
import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402

from app.api.main import app  # noqa: E402
from tests.test_accounts import PASSWORD, register  # noqa: E402

TOO_MANY = "Too many attempts. Please wait 15 minutes and try again."


def from_ip(ip: str) -> dict:
    """The client's address as the frontend proxy forwards it."""
    return {"x-forwarded-for": f"{ip}, 10.0.0.1"}


@pytest_asyncio.fixture
async def anon(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


def assert_too_many(resp: httpx.Response) -> None:
    assert resp.status_code == 429, resp.text
    assert resp.json() == {"error": "too_many_requests", "message": TOO_MANY}


async def test_the_eleventh_sign_in_from_one_address_in_15_minutes_is_refused(anon):
    await register(anon, "ana@example.com")
    body = {"email": "ana@example.com", "password": PASSWORD}

    async def sign_in(ip: str) -> httpx.Response:
        return await anon.post("/api/auth/sign-in", json=body, headers=from_ip(ip))

    for _ in range(10):
        assert (await sign_in("1.2.3.4")).is_success
    assert_too_many(await sign_in("1.2.3.4"))
    assert (await sign_in("5.6.7.8")).is_success  # another address is not affected


async def test_the_eleventh_registration_from_one_address_is_refused(anon):
    for n in range(10):
        resp = await anon.post(
            "/api/auth/register",
            json={"email": f"u{n}@example.com", "password": PASSWORD},
            headers=from_ip("1.2.3.4"),
        )
        assert resp.status_code == 200, resp.text
    assert_too_many(
        await anon.post(
            "/api/auth/register",
            json={"email": "u10@example.com", "password": PASSWORD},
            headers=from_ip("1.2.3.4"),
        )
    )


async def test_after_five_wrong_passwords_an_email_is_refused_from_any_address(anon):
    await register(anon, "ana@example.com")
    wrong = {"email": "ana@example.com", "password": "wrong password!"}
    for n in range(5):
        resp = await anon.post("/api/auth/sign-in", json=wrong, headers=from_ip(f"9.9.9.{n}"))
        assert resp.status_code == 401
    right = {"email": "ANA@example.com", "password": PASSWORD}  # the same email, other case
    assert_too_many(await anon.post("/api/auth/sign-in", json=right, headers=from_ip("8.8.8.8")))
    # another account is not affected
    await register(anon, "bo@example.com")
    bo = {"email": "bo@example.com", "password": PASSWORD}
    assert (await anon.post("/api/auth/sign-in", json=bo, headers=from_ip("8.8.8.8"))).is_success


@pytest.mark.parametrize("route", ["members", "join"])
async def test_adding_members_and_joining_by_link_are_limited_per_address(anon, route):
    await register(anon, "owner@example.com")
    ws_id = (await anon.post("/api/workspaces", json={})).json()["id"]

    async def attempt() -> httpx.Response:
        if route == "members":
            url, body = f"/api/workspaces/{ws_id}/members", {"email": "x@example.com"}
        else:
            url, body = "/api/share-links/join", {"token": "not-a-token"}
        return await anon.post(url, json=body, headers=from_ip("1.2.3.4"))

    for _ in range(10):
        assert (await attempt()).status_code in (403, 422)
    assert_too_many(await attempt())
