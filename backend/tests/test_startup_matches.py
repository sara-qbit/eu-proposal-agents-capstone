"""Ticket 17: EU Funding for Startups, "Find matches". Open (and forthcoming) calls ranked by the
Startup Profile with the call embeddings and keywords, PM Organisations ranked by the matching
CORDIS Projects they coordinated, and one structured LLM call that explains each call. Tested
through the API with recorded Portal, OpenAlex and LLM responses."""

import asyncio
import json

import httpx
import pytest
import pytest_asyncio
import respx

from app.agents import guard, search, startup_matches
from app.config import get_settings
from app.errors import ExternalAPIError, LLMOutputError
from app.llm import Usage
from tests.conftest import load_fixture, signed_in_client

RECORDED = load_fixture("startup_matches.json")
QS = "HORIZON-CL4-2027-DIGITAL-EMERGING-01-41"
ECCC = "HORIZON-CL3-2027-02-CS-ECCC-01"
CLOSED = "HORIZON-CL5-2023-D3-03-03"
AWARDS = "https://api.openalex.org/awards"
INSTITUTIONS = "https://api.openalex.org/institutions"

PROFILE = {
    "name": "Quantum Sensors",
    "expertise": "Low-power quantum magnetometers for medical imaging; two hospital pilots run.",
    "keywords": ["quantum sensing", "medical imaging"],
    "country": "Estonia",
    "team_size": 8,
    "roles": ["technology", "pilot"],
}


class FakeLLM:
    """The recorded structured answers, by schema: the guard's verdict and the call fits."""

    def __init__(self, fits: dict | None = None, guard: str = "allow"):
        self.fits = RECORDED["llm"] if fits is None else fits
        self.guard = guard
        self.explained = 0

    async def __call__(self, schema, system, user, model_key=None, **kwargs):
        if schema is guard.GuardVerdict:
            if self.guard == "down":
                raise ExternalAPIError("openrouter", "The AI model is not responding.")
            return schema(allowed=self.guard == "allow", reason="test"), Usage()
        self.explained += 1
        return schema.model_validate(self.fits), Usage(input_tokens=900, output_tokens=300,
                                                       cost_usd=0.002)  # fmt: skip


async def fake_embed(texts):
    """'quantum' texts point one way, all others the opposite way."""
    return [[1.0, 0.0] + [0.0] * 1534 if "quantum" in t.lower() else [0.0, 1.0] + [0.0] * 1534
            for t in texts], Usage()  # fmt: skip


def awards_for(request: httpx.Request) -> httpx.Response:
    text = request.url.params.get("filter", "")
    key = "awards_magnetometer" if "magnetometer" in text else "awards_imaging"
    return httpx.Response(200, json=RECORDED[key])


@pytest_asyncio.fixture
async def client(clean_db, llm_on):
    async with signed_in_client() as c:
        yield c


@pytest.fixture
def llm(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(guard, "structured_call", fake)
    monkeypatch.setattr(startup_matches, "structured_call", fake)
    monkeypatch.setattr(search, "embed_texts", fake_embed)
    monkeypatch.setattr(startup_matches, "embed_texts", fake_embed)
    return fake


@pytest.fixture
def services():
    with respx.mock(assert_all_called=False) as mock:
        portal = mock.post(get_settings().portal_search_url).mock(
            return_value=httpx.Response(200, json=RECORDED["portal"])
        )
        awards = mock.get(AWARDS).mock(side_effect=awards_for)
        mock.get(INSTITUTIONS).mock(return_value=httpx.Response(200, json=RECORDED["institutions"]))
        yield {"portal": portal, "awards": awards}


async def find(client, profile: dict | None = PROFILE) -> httpx.Response:
    if profile is not None:
        r = await client.put("/api/startups/profile", json=profile)
        assert r.status_code == 200, r.text
    return await client.post("/api/startups/matches", json={})


async def test_only_calls_still_open_are_matched_each_with_why_role_and_scope_items(
    client, llm, services
):
    r = await find(client)

    assert r.status_code == 200, r.text
    calls = r.json()["calls"]
    assert [c["id"] for c in calls] == [QS, ECCC]  # the closed call is left out
    first = calls[0]
    assert first["status"] == "Open" and first["deadline"] == "2030-04-15"
    assert first["budget_text"] == "€3–4M"  # the EU contribution per project
    assert first["url"].endswith(QS)
    assert first["role"].startswith("Technology provider")
    assert first["scope_items"] == [
        "Develop low-power quantum magnetometers for imaging of the heart and brain.",
        "Involve SMEs that bring the sensors to market.",
    ]
    assert calls[1]["status"] == "Forthcoming"
    for call in calls:
        assert call["why"] and call["role"] and call["scope_items"]
    assert calls[0]["score"] > calls[1]["score"]


def award(pid: str, org: str, oid: str, year: int, scheme: str = "HORIZON - HORIZON-RIA") -> dict:
    """An OpenAlex award in the recorded shape (only the fields the Action reads)."""
    return {
        "id": f"https://openalex.org/G{pid}", "display_name": f"Project {pid}",
        "funder_award_id": pid, "funder_scheme": scheme, "start_year": year,
        "start_date": f"{year}-01-01", "landing_page_url": f"https://cordis.europa.eu/project/id/{pid}",
        "institution_awarded": [{"id": f"https://openalex.org/{oid}", "display_name": org,
                                 "country_code": "DE"}],
        "lead_investigator": {"given_name": "Ada", "family_name": "Person",
                              "affiliation": {"name": org}},
    }  # fmt: skip


async def test_pm_organisations_are_ranked_by_matching_coordinated_projects_then_recency(
    client, llm, services
):
    services["awards"].mock(return_value=httpx.Response(200, json={"results": [
        award("1", "Older Pair", "I1", 2019), award("2", "Older Pair", "I1", 2020),
        award("3", "One Recent", "I2", 2025),
        award("4", "Recent Pair", "I3", 2018), award("5", "Recent Pair", "I3", 2024),
        award("6", "A Fellowship Host", "I4", 2026, "HORIZON - HORIZON-TMA-MSCA-PF-EF"),
    ]}))  # fmt: skip

    organisations = (await find(client)).json()["organisations"]

    assert [o["name"] for o in organisations] == ["Recent Pair", "Older Pair", "One Recent"]
    best = organisations[0]
    assert best["latest_year"] == 2024
    assert [(p["id"], p["year"]) for p in best["projects"]] == [("5", 2024), ("4", 2018)]
    assert best["projects"][0]["url"] == "https://cordis.europa.eu/project/id/5"


async def test_pm_organisations_carry_public_links_and_the_disclaimer(client, llm, services):
    organisations = (await find(client)).json()["organisations"]

    assert organisations, "the recorded CORDIS Projects have coordinators"
    by_name = {o["name"]: o for o in organisations}
    assert by_name["Tecnalia"]["website"].startswith("http")  # from OpenAlex institutions
    assert organisations[0]["name"] == "Tecnalia"  # the most recent matching project (2025)
    for org in organisations:
        assert org["disclaimer"].startswith("Suggestions only")
        assert all(
            p["url"].startswith("https://cordis.europa.eu/project/") for p in org["projects"]
        )
    names = {o["name"] for o in organisations}
    assert "Max Planck Society" not in names  # an individual fellowship is not a consortium
    assert len(organisations) <= 10


async def test_no_person_names_or_contact_details_reach_the_output(client, llm, services):
    r = await find(client)

    out = r.text + (await client.get("/api/startups/profile")).text
    for personal in ("Maria", "Exampleton", "orcid", "Ada", "Person", "maria@example.com",
                     "+49 30 1234567", "@"):  # fmt: skip
        assert personal not in out
    assert "maria@example.com" in json.dumps(RECORDED["llm"])  # the model did write one


async def test_the_latest_matches_are_saved_with_the_profile(client, llm, services):
    found = (await find(client)).json()
    assert found.pop("new_calls") == []  # ticket 20: shown with the new matches, not saved

    view = (await client.get("/api/startups/profile")).json()
    assert view["matches"] == found
    # saving the profile again keeps the matches until the next search
    await client.put("/api/startups/profile", json={**PROFILE, "team_size": 9})
    assert (await client.get("/api/startups/profile")).json()["matches"] == found


async def test_another_users_matches_stay_their_own(client, llm, services):
    await find(client)
    async with signed_in_client() as other:
        assert (await other.get("/api/startups/profile")).json()["matches"] is None


async def test_with_the_guard_down_matches_are_ranked_without_llm_text(client, llm, services):
    llm.guard = "down"

    found = (await find(client)).json()

    assert [c["id"] for c in found["calls"]] == [QS, ECCC]
    assert all(not c["why"] and not c["role"] and not c["scope_items"] for c in found["calls"])
    assert found["organisations"]
    assert any("safety check is unavailable" in n for n in found["notices"])
    assert llm.explained == 0


async def test_a_profile_the_guard_refuses_is_not_matched(client, llm, services):
    llm.guard = "refuse"

    r = await find(client)

    assert r.status_code == 422
    assert r.json()["message"].startswith("I can only help with EU funding proposals")
    assert llm.explained == 0 and services["portal"].call_count == 0
    assert await guard_calls_logged() == 1  # the refusal still cost one guard call (C62)


async def guard_calls_logged() -> int:
    from app.db.database import get_pool

    async with get_pool().connection() as conn:
        cur = await conn.execute(
            "SELECT count(*) FROM usage_log WHERE action = 'guard' AND user_id IS NOT NULL"
        )
        return (await cur.fetchone())[0]


@pytest.mark.parametrize(
    ("profile", "message"),
    [
        (None, "Save your Startup Profile first: the matches are found from it."),
        ({"country": "Estonia"},
         "Describe your expertise or give domain keywords in your Startup Profile first."),
    ],
)  # fmt: skip
async def test_matches_need_a_saved_profile_with_expertise(client, llm, services, profile, message):
    r = await find(client, profile)

    assert r.status_code == 422 and r.json()["message"] == message
    assert services["portal"].call_count == 0 and llm.explained == 0


async def test_signed_out_nobody_finds_matches(clean_db):
    from app.api.main import app

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        assert (await c.post("/api/startups/matches", json={})).status_code == 401


async def test_match_searches_are_limited_per_user_and_hour(client, llm, services, llm_on):
    llm_on.actions_per_hour = 1
    try:
        assert (await find(client)).status_code == 200
        r = await client.post("/api/startups/matches", json={})
        assert r.status_code == 422
        assert r.json()["message"].startswith("You reached the limit of 1 match searches per hour")
        async with signed_in_client() as other:  # another user has their own limit
            assert (await find(other)).status_code == 200
    finally:
        llm_on.actions_per_hour = 30


async def test_the_tool_budget_stops_further_requests(client, llm, services, monkeypatch):
    monkeypatch.setattr(startup_matches, "TOOL_BUDGET", 3)  # Portal, embeddings, one CORDIS query

    found = (await find(client)).json()

    assert services["awards"].call_count == 1
    assert found["calls"] and found["organisations"]
    assert startup_matches.BUDGET_SPENT in found["notices"]


async def test_a_tool_off_the_allowlist_is_never_run(client, llm, services, monkeypatch):
    monkeypatch.setattr(startup_matches, "ALLOWED_TOOLS", ("portal_calls", "call_embeddings"))

    found = (await find(client)).json()

    assert services["awards"].call_count == 0 and found["organisations"] == []
    assert "⛔ Blocked a tool this Action may not use: cordis_projects" in found["notices"]


async def test_with_the_portal_down_example_calls_still_open_are_matched(client, llm, services):
    services["portal"].mock(return_value=httpx.Response(503))

    found = (await find(client)).json()

    assert "The EU Portal is not responding; showing example calls." in found["notices"]
    assert found["calls"] and all(c["status"] != "Closed" for c in found["calls"])


async def test_when_the_model_fails_the_ranking_still_stands(client, llm, services, monkeypatch):
    async def broken(schema, system, user, model_key=None, **kwargs):
        raise LLMOutputError(detail="out of schema twice")

    monkeypatch.setattr(startup_matches, "structured_call", broken)

    r = await find(client)

    assert r.status_code == 200
    found = r.json()
    assert [c["id"] for c in found["calls"]] == [QS, ECCC] and not found["calls"][0]["why"]
    assert any(n.startswith(startup_matches.NO_EXPLANATIONS) for n in found["notices"])


async def test_a_rank_only_run_keeps_the_earlier_explanations_of_calls_still_matched(
    client, llm, services
):
    """C58: with the guard down, the saved why, role and Scope items of a call stay."""
    first = (await find(client)).json()
    llm.guard = "down"

    again = (await client.post("/api/startups/matches", json={})).json()

    assert [c["id"] for c in again["calls"]] == [QS, ECCC]
    for before, after in zip(first["calls"], again["calls"], strict=True):
        assert (after["why"], after["role"], after["scope_items"]) == (
            before["why"], before["role"], before["scope_items"],
        )  # fmt: skip
    assert startup_matches.KEPT_EXPLANATIONS in again["notices"]
    saved = (await client.get("/api/startups/profile")).json()["matches"]
    assert saved["calls"][0]["why"] == first["calls"][0]["why"]


async def test_parallel_match_searches_cannot_pass_the_limit(client, llm, services, llm_on):
    """C57: a run counts when it starts, so requests sent at once do not all pass the check."""
    llm_on.actions_per_hour = 1
    try:
        await client.put("/api/startups/profile", json=PROFILE)
        results = await asyncio.gather(
            *(client.post("/api/startups/matches", json={}) for _ in range(3))
        )
        assert sorted(r.status_code for r in results) == [200, 422, 422]
    finally:
        llm_on.actions_per_hour = 30


async def test_a_match_search_that_failed_still_counts(client, llm, services, llm_on, monkeypatch):
    """C57: a run that stopped with an error used the limit too."""

    def broken_graph():
        class Graph:
            async def ainvoke(self, state):
                raise ExternalAPIError("portal", "The Portal is down.")

        return Graph()

    llm_on.actions_per_hour = 1
    try:
        monkeypatch.setattr(startup_matches, "graph", broken_graph)
        assert (await find(client)).status_code == 502
        r = await client.post("/api/startups/matches", json={})
        assert r.status_code == 422
        assert r.json()["message"].startswith("You reached the limit of 1 match searches per hour")
    finally:
        llm_on.actions_per_hour = 30
