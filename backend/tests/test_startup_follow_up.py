"""Ticket 20: EU Funding for Startups, follow-up. A shortlist of calls and PM Organisations saved
per account, a "new since your last visit" badge on matching calls, and "Open a Workspace from
this call" with the startup as partner 1. Tested through the API, starting from the recorded
matches of ticket 17."""

# ruff: noqa: F811  (the fixtures of tickets 17 and 18 are imported by name)
from datetime import UTC, datetime, timedelta

import pytest

from app.domain.startup_follow_up import VISIT_GAP, next_visit
from tests.conftest import signed_in_client
from tests.test_startup_matches import ECCC, PROFILE, QS, services  # noqa: F401
from tests.test_startup_outreach import ORGS, client, llm, matched  # noqa: F401


async def mark(client, kind: str, key: str, saved: bool = True):
    return await client.post(
        "/api/startups/shortlist", json={"kind": kind, "key": key, "saved": saved}
    )


# --- the shortlist ------------------------------------------------------------------------------


async def test_the_shortlist_is_saved_per_account(client, matched):
    assert (await mark(client, "call", QS)).status_code == 200
    saved = await mark(client, "organisation", ORGS[0])
    assert saved.status_code == 200, saved.text
    assert [c["id"] for c in saved.json()["calls"]] == [QS]
    assert [o["name"] for o in saved.json()["organisations"]] == [ORGS[0]]

    again = (await client.get("/api/startups/profile")).json()["shortlist"]
    assert [c["id"] for c in again["calls"]] == [QS]
    assert again["calls"][0]["title"]  # a saved copy, with the call's details
    assert again["organisations"][0]["disclaimer"].startswith("Suggestions only")

    async with signed_in_client() as other:
        theirs = (await other.get("/api/startups/profile")).json()
        assert theirs["shortlist"] == {"calls": [], "organisations": []}
        assert (await mark(other, "call", QS)).status_code == 422  # not among their matches


async def test_a_shortlisted_item_stays_after_new_matches_until_it_is_removed(client, matched, db):
    await mark(client, "call", QS)
    await mark(client, "call", QS)  # saving twice keeps one copy
    await mark(client, "call", ECCC)
    async with db.connection() as conn:  # newer matches no longer list any call
        await conn.execute(
            "UPDATE startup_profiles SET matches = jsonb_set(matches, '{calls}', '[]')"
        )
    kept = (await client.get("/api/startups/profile")).json()["shortlist"]
    assert [x["id"] for x in kept["calls"]] == [QS, ECCC]

    removed = await mark(client, "call", QS, saved=False)
    assert [x["id"] for x in removed.json()["calls"]] == [ECCC]


async def test_only_saved_matches_can_be_shortlisted(client, matched):
    unknown = await mark(client, "call", "HORIZON-UNKNOWN-01")
    assert unknown.status_code == 422
    assert "matching" in unknown.json()["message"]
    assert (await mark(client, "organisation", "Nobody Ltd")).status_code == 422
    assert (await mark(client, "partner", QS)).status_code == 422


# --- "new since your last visit" ----------------------------------------------------------------

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def test_a_first_visit_shows_nothing_as_new():
    assert next_visit(last_seen=None, since=None, now=NOW) == (None, NOW)


def test_a_visit_after_an_hour_away_shows_what_came_since_the_page_was_last_open():
    last = NOW - VISIT_GAP - timedelta(minutes=1)
    assert next_visit(last_seen=last, since=None, now=NOW) == (last, NOW)


def test_a_reload_within_the_hour_keeps_the_same_visit_and_its_badges():
    since = NOW - timedelta(days=2)
    last = NOW - timedelta(minutes=20)
    assert next_visit(last_seen=last, since=since, now=NOW) == (since, NOW)


async def test_the_badge_shows_only_calls_first_seen_after_the_last_visit(client, matched, db):
    first = (await client.post("/api/startups/visit")).json()
    assert first["new_calls"] == []  # a first visit: nothing is new yet

    async with db.connection() as conn:  # the last visit was 2 hours ago
        await conn.execute("UPDATE startup_profiles SET last_seen_at = now() - interval '2 hours'")
        await conn.execute(
            "UPDATE calls SET first_seen_at = now() - interval '3 hours' WHERE id = %s", (ECCC,)
        )
        await conn.execute(
            "UPDATE calls SET first_seen_at = now() - interval '1 hour' WHERE id = %s", (QS,)
        )

    view = (await client.post("/api/startups/visit")).json()
    assert view["new_calls"] == [QS]
    reload = (await client.post("/api/startups/visit")).json()
    assert reload["new_calls"] == [QS]  # a reload keeps the badges
    assert (await client.get("/api/startups/profile")).json()["new_calls"] == [QS]


async def test_signed_out_there_is_no_shortlist_or_visit(clean_db):
    import httpx

    from app.api.main import app

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://test"
    ) as anon:
        assert (await anon.post("/api/startups/visit")).status_code == 401
        assert (await mark(anon, "call", QS)).status_code == 401
        assert (await anon.post("/api/startups/workspace", json={"call_id": QS})).status_code == 401


# --- "Open a Workspace from this call" -----------------------------------------------------------


async def test_a_workspace_opened_from_a_call_has_the_startup_as_partner_1_and_the_call(
    client, matched
):
    r = await client.post("/api/startups/workspace", json={"call_id": QS})
    assert r.status_code == 200, r.text
    ws = r.json()
    assert ws["name"] == f"{PROFILE['name']} · {QS}"
    assert ws["target"] == QS and ws["saved"] == {QS: True}
    first = ws["partners"][0]
    assert (first["name"], first["country"], first["status"]) == (
        "Quantum Sensors",
        "Estonia",
        "MS",
    )
    assert first["type"] == "SME" and first["role"] == "beneficiary" and first["gep"] is False
    assert len(ws["partners"]) == 3  # the two example partners stay

    mine = (await client.get("/api/workspaces")).json()
    assert mine[0]["id"] == ws["id"] and mine[0]["role"] == "owner"  # opened next


async def test_only_a_matching_or_shortlisted_call_opens_a_workspace(client, matched):
    assert (await mark(client, "call", ECCC)).status_code == 200
    assert (await client.post("/api/startups/workspace", json={"call_id": ECCC})).status_code == 200
    refused = await client.post("/api/startups/workspace", json={"call_id": "HORIZON-UNKNOWN-01"})
    assert refused.status_code == 422


@pytest.mark.parametrize(("size", "org_type"), [("micro", "SME"), ("not_sme", "COMP")])
def test_the_startup_partner_is_an_sme_unless_its_figures_rule_it_out(size, org_type):
    from app.domain.startup_follow_up import startup_partner
    from app.domain.startups import StartupProfile

    profile = StartupProfile(name="", country="Norway", team_size=8 if size == "micro" else 300)
    partner = startup_partner(profile)
    assert partner.type == org_type
    assert (partner.name, partner.status, partner.id) == ("", "AC", 1)


async def test_a_call_past_its_deadline_opens_no_workspace(client, matched, db):
    """C65: a shortlisted copy can outlive its call; once closed it opens no Workspace."""
    assert (await mark(client, "call", QS)).status_code == 200
    async with db.connection() as conn:
        await conn.execute(
            "UPDATE startup_profiles SET shortlist = jsonb_set(shortlist, '{calls,0,deadline}', "
            "'\"2020-01-31\"'), matches = jsonb_set(matches, '{calls}', '[]')"
        )
    r = await client.post("/api/startups/workspace", json={"call_id": QS})
    assert r.status_code == 422
    assert r.json()["message"] == "This call is closed, so it cannot open a Workspace."


def test_a_call_is_closed_after_its_deadline_day():
    from datetime import date

    from app.domain.startup_follow_up import call_closed
    from app.domain.startups import MatchedCall

    call = MatchedCall(id="x", title="t", programme="p", status="Open", score=1,
                       deadline="2026-12-08")  # fmt: skip
    assert not call_closed(call, date(2026, 12, 8))  # it closes at the end of the day
    assert call_closed(call, date(2026, 12, 9))
    assert not call_closed(call.model_copy(update={"deadline": ""}), date(2030, 1, 1))
