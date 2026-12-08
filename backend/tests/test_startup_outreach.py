"""Ticket 18: EU Funding for Startups, "Draft outreach". For one of the saved matching calls and up
to five of the saved PM Organisations, one structured LLM call drafts a pitch email per
organisation and a one-page Capability Statement from the Startup Profile. Tested through the API
with the recorded Portal and OpenAlex responses of ticket 17 and a recorded outreach answer."""

import httpx
import pytest
import pytest_asyncio

from app.agents import guard, search, startup_matches, startup_outreach
from app.errors import LLMOutputError
from app.llm import Usage
from tests.conftest import load_fixture, signed_in_client
from tests.test_startup_matches import (  # noqa: F401
    PROFILE,
    QS,
    FakeLLM,
    fake_embed,
    guard_calls_logged,
    services,
)

RECORDED = load_fixture("startup_outreach.json")
TITLE = "Quantum sensing for medical imaging"
ORGS = ["Tecnalia", "VTT Technical Research Centre of Finland"]


class FakeOutreachLLM(FakeLLM):
    """FakeLLM of ticket 17, which also answers the outreach schema with the recorded draft."""

    def __init__(self):
        super().__init__()
        self.drafted = 0
        self.prompt = ""

    async def __call__(self, schema, system, user, model_key=None, **kwargs):
        if schema is startup_outreach.OutreachDraft:
            self.drafted += 1
            self.prompt = user
            return schema.model_validate(RECORDED), Usage(input_tokens=1200, output_tokens=700,
                                                          cost_usd=0.003)  # fmt: skip
        return await super().__call__(schema, system, user, model_key, **kwargs)


@pytest_asyncio.fixture
async def client(clean_db, llm_on):
    async with signed_in_client() as c:
        yield c


@pytest.fixture
def llm(monkeypatch):
    fake = FakeOutreachLLM()
    monkeypatch.setattr(guard, "structured_call", fake)
    monkeypatch.setattr(startup_matches, "structured_call", fake)
    monkeypatch.setattr(startup_outreach, "structured_call", fake)
    monkeypatch.setattr(search, "embed_texts", fake_embed)
    monkeypatch.setattr(startup_matches, "embed_texts", fake_embed)
    return fake


@pytest_asyncio.fixture
async def matched(client, llm, services):  # noqa: F811
    """A saved profile with its saved matches (ticket 17), the outreach's starting point."""
    assert (await client.put("/api/startups/profile", json=PROFILE)).status_code == 200
    found = await client.post("/api/startups/matches", json={})
    assert found.status_code == 200, found.text
    names = [o["name"] for o in found.json()["organisations"]]
    assert set(ORGS) <= set(names), names
    return {k: v for k, v in found.json().items() if k != "new_calls"}  # as saved


async def draft(client, call_id: str = QS, organisations: list[str] | None = None):
    body = {"call_id": call_id, "organisations": ORGS if organisations is None else organisations}
    return await client.post("/api/startups/outreach", json=body)


async def test_the_emails_and_the_statement_name_the_call_and_the_startups_role(
    client, llm, matched
):
    r = await draft(client)

    assert r.status_code == 200, r.text
    out = r.json()
    assert out["call_id"] == QS and out["call_title"] == TITLE
    # one email per ticked PM Organisation, in the order ticked; none for others
    assert [e["organisation"] for e in out["emails"]] == ORGS
    for email in out["emails"]:
        assert QS in email["body"]  # the call is named, added where the model left it out
        assert "Technology provider" in email["body"]  # the startup's role
        assert email["text"].startswith(f"Subject: {email['subject']}\n\n")
    statement = out["statement"]
    assert statement["call"] == f"{TITLE} ({QS})"
    assert statement["role"].startswith("Technology provider")
    assert f"{TITLE} ({QS})" in statement["text"] and "Technology provider" in statement["text"]
    # facts come from the profile, not from the model
    assert "Country: Estonia (EU Member State, Widening country)" in statement["key_facts"]
    assert "Team size: 8 people" in statement["key_facts"]
    assert out["drafted_at"]


async def test_no_contact_details_reach_the_drafts(client, llm, matched):
    out = (await draft(client)).text

    for contact in ("founder@quantum-sensors.example", "+372 5555 1234", "ceo@quantum-sensors",
                    "@"):  # fmt: skip
        assert contact not in out
    assert "Thales" not in out  # an email for an organisation nobody ticked is dropped


async def test_the_latest_drafts_are_saved_with_the_profile_and_stay_their_owners(
    client, llm, matched
):
    drafted = (await draft(client)).json()

    view = (await client.get("/api/startups/profile")).json()
    assert view["outreach"] == drafted and view["matches"] == matched
    async with signed_in_client() as other:
        assert (await other.get("/api/startups/profile")).json()["outreach"] is None


async def test_an_organisation_the_model_skipped_is_named_in_a_notice(client, llm, matched):
    recorded = RECORDED["emails"]
    RECORDED["emails"] = recorded[:1]
    try:
        out = (await draft(client)).json()
    finally:
        RECORDED["emails"] = recorded

    assert [e["organisation"] for e in out["emails"]] == ["Tecnalia"]
    assert out["notices"] == [startup_outreach.MISSING_EMAIL.format(name=ORGS[1])]


@pytest.mark.parametrize(
    ("call_id", "organisations", "message"),
    [
        ("HORIZON-CL5-2023-D3-03-03", ORGS, startup_outreach.UNKNOWN_CALL),  # closed: not a match
        (QS, [], startup_outreach.NO_ORGANISATIONS),
        (QS, ["Tecnalia", "Unknown Org"], startup_outreach.UNKNOWN_ORGANISATION),
    ],
)
async def test_only_a_saved_matching_call_and_one_to_five_saved_organisations_are_drafted(
    client, llm, matched, call_id, organisations, message
):
    r = await draft(client, call_id, organisations)

    assert r.status_code == 422 and r.json()["message"] == message
    assert llm.drafted == 0


async def test_more_organisations_than_the_limit_are_refused(client, llm, matched, monkeypatch):
    monkeypatch.setattr(startup_outreach, "MAX_ORGANISATIONS", 1)

    r = await draft(client)

    assert r.status_code == 422 and llm.drafted == 0


async def test_outreach_needs_a_profile_and_saved_matches(client, llm):
    assert (await draft(client)).json()["message"] == startup_outreach.NO_PROFILE
    await client.put("/api/startups/profile", json=PROFILE)
    r = await draft(client)
    assert r.status_code == 422 and r.json()["message"] == startup_outreach.NO_MATCHES
    assert llm.drafted == 0


async def test_with_the_guard_down_nothing_is_drafted(client, llm, matched):
    llm.guard = "down"

    r = await draft(client)

    assert r.status_code == 502 and r.json()["message"] == startup_outreach.GUARD_DOWN
    assert llm.drafted == 0
    assert (await client.get("/api/startups/profile")).json()["outreach"] is None


async def test_a_profile_the_guard_refuses_is_not_drafted(client, llm, matched):
    llm.guard = "refuse"

    r = await draft(client)

    assert r.status_code == 422
    assert r.json()["message"].startswith("I can only help with EU funding proposals")
    assert llm.drafted == 0
    assert await guard_calls_logged() == 2  # the matching run's and the refused one (C62)


async def test_when_the_model_fails_its_error_is_shown_and_older_drafts_stay(
    client, llm, matched, monkeypatch
):
    first = (await draft(client)).json()

    async def broken(schema, system, user, model_key=None, **kwargs):
        if schema is startup_outreach.OutreachDraft:
            raise LLMOutputError(detail="out of schema twice")
        return await llm(schema, system, user, model_key, **kwargs)

    monkeypatch.setattr(startup_outreach, "structured_call", broken)

    r = await draft(client)

    assert r.status_code == 502
    assert r.json()["message"] == "The agent's answer was incomplete, please try again."
    assert (await client.get("/api/startups/profile")).json()["outreach"] == first


async def test_without_an_ai_connection_outreach_says_so(client, llm, matched, llm_on):
    llm_on.openrouter_api_key = ""
    try:
        r = await draft(client)
    finally:
        llm_on.openrouter_api_key = "test-key"

    assert r.status_code == 502 and r.json()["message"] == startup_outreach.NO_AI


async def test_outreach_drafts_are_limited_per_user_and_hour(client, llm, matched, llm_on):
    llm_on.actions_per_hour = 1
    try:
        assert (await draft(client)).status_code == 200
        r = await draft(client)
        assert r.status_code == 422
        assert r.json()["message"].startswith("You reached the limit of 1 outreach drafts per hour")
    finally:
        llm_on.actions_per_hour = 30


async def test_the_prompt_holds_the_profile_call_and_organisations_as_data(client, llm, matched):
    await draft(client)

    assert '<data source="Startup Profile">' in llm.prompt and "Estonia" in llm.prompt
    assert f"call_id: {QS}" in llm.prompt
    assert "organisation: Tecnalia" in llm.prompt and "Thales" not in llm.prompt


async def test_signed_out_nobody_drafts_outreach(clean_db):
    from app.api.main import app

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        r = await c.post("/api/startups/outreach", json={"call_id": QS, "organisations": ORGS})
        assert r.status_code == 401


async def test_a_draft_that_leaves_out_the_role_or_the_call_id_gets_both(
    client, llm, matched, monkeypatch
):
    changed = {
        "statement": {**RECORDED["statement"], "role": "We build the sensors for the pilots."},
        "emails": [
            {"organisation": "Tecnalia (Spain)", "subject": "Quantum sensing",  # name varied
             "body": f"Dear Tecnalia team,\n\nWe would like to join you for {TITLE}.\n\n"
                     "Kind regards,\n[Your name]"},
        ],
    }  # fmt: skip
    llm_answer = startup_outreach.OutreachDraft.model_validate(changed)

    async def answer(schema, system, user, model_key=None, **kwargs):
        if schema is startup_outreach.OutreachDraft:
            return llm_answer, Usage()
        return await llm(schema, system, user, model_key, **kwargs)

    monkeypatch.setattr(startup_outreach, "structured_call", answer)

    out = (await draft(client, organisations=["Tecnalia"])).json()

    assert out["statement"]["role"] == "Technology provider: We build the sensors for the pilots."
    [email] = out["emails"]
    assert email["organisation"] == "Tecnalia"
    assert email["body"].startswith(f"Re: {TITLE} ({QS}) · Our role: Technology provider\n\n")
