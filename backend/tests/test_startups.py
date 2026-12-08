"""Ticket 16: EU Funding for Startups: the eligibility-at-a-glance rules and the Startup Profile."""

import httpx
import pytest

from app.api.main import app
from app.domain.startups import (
    StartupProfile,
    at_a_glance,
    country_status,
    funding_rates,
    sme_status,
)
from tests.conftest import signed_in_client


@pytest.mark.parametrize(
    ("headcount", "turnover", "balance", "expected"),
    [
        (9, 2_000_000, None, "micro"),  # under 10 staff and at most €2M turnover
        (9, 3_000_000, 2_000_000, "micro"),  # balance sheet ≤ €2M is enough
        (10, 1_000_000, None, "small"),  # 10 staff is no longer micro
        (49, 10_000_000, None, "small"),
        (49, 11_000_000, 10_000_000, "small"),
        (50, 5_000_000, None, "medium"),
        (249, 50_000_000, None, "medium"),
        (249, 60_000_000, 43_000_000, "medium"),  # turnover too high, balance sheet ≤ €43M
        (249, 60_000_000, 44_000_000, "not_sme"),  # both financial ceilings passed
        (250, 1_000_000, None, "not_sme"),  # 250 staff is never an SME
    ],
)
def test_the_eu_sme_definition_uses_headcount_and_turnover_or_balance_sheet(
    headcount, turnover, balance, expected
):
    assert sme_status(headcount, turnover, balance).size == expected


def test_without_financial_figures_the_sme_status_is_to_be_confirmed():
    result = sme_status(12, None, None)
    assert result.size == "check"
    assert "turnover" in result.text
    assert sme_status(None, 1_000_000, None).size == "check"  # no team size yet
    assert sme_status(300, None, None).size == "not_sme"  # headcount alone rules it out


@pytest.mark.parametrize(
    ("country", "status", "widening"),
    [
        ("Germany", "MS", False),
        ("Poland", "MS", True),  # a Widening Member State
        ("Portugal", "MS", True),
        ("Norway", "AC", False),
        ("United Kingdom", "AC", False),
        ("Ukraine", "AC", True),  # a Widening Associated Country
        ("Türkiye", "AC", True),
        ("United States", "OTHER", False),
        (" poland ", "MS", True),  # typed names are matched loosely
    ],
)
def test_country_status_is_member_state_associated_or_other_and_widening(country, status, widening):
    result = country_status(country)
    assert (result.status, result.widening) == (status, widening)


def test_a_widening_country_is_told_consortia_look_for_partners_like_it():
    assert "actively look for partners" in country_status("Estonia").text
    assert "actively look for partners" not in country_status("France").text


def test_a_startup_is_funded_100_percent_in_research_actions_and_70_in_innovation_actions():
    rates = {r.action_type: r.rate for r in funding_rates()}
    assert rates == {"RIA": 100, "IA": 70, "CSA": 100}


def test_eligibility_at_a_glance_starts_with_registering_a_pic():
    profile = StartupProfile(country="Estonia", team_size=8, turnover=900_000)
    glance = at_a_glance(profile)
    assert glance.sme.size == "micro"
    assert glance.country.widening
    assert "PIC" in glance.first_steps[0]


# --- the Startup Profile, through the HTTP API ---------------------------------------------

PROFILE = {
    "name": "Quantum Sensors OÜ",
    "expertise": "Quantum magnetometers for medical imaging",
    "keywords": ["quantum sensing", "medical imaging", "Quantum sensing "],
    "country": "Estonia",
    "team_size": 8,
    "founded": 2021,
    "trl": 5,
    "roles": ["technology", "pilot"],
    "past_grants": "EIC Pathfinder 2023",
    "available_time": "quarter",
    "turnover": 900000,
}


EMPTY_VIEW = {
    "profile": None,
    "glance": None,
    "matches": None,
    "outreach": None,
    "shortlist": {"calls": [], "organisations": []},
    "new_calls": [],
}


async def test_a_saved_profile_comes_back_to_its_owner_with_eligibility_at_a_glance(clean_db):
    async with signed_in_client() as owner:
        empty = await owner.get("/api/startups/profile")
        assert empty.status_code == 200
        assert empty.json() == EMPTY_VIEW

        saved = await owner.put("/api/startups/profile", json=PROFILE)
        assert saved.status_code == 200, saved.text
        assert saved.json()["profile"]["keywords"] == ["quantum sensing", "medical imaging"]

        again = (await owner.get("/api/startups/profile")).json()
        assert again["profile"]["expertise"] == PROFILE["expertise"]
        assert again["glance"]["sme"]["size"] == "micro"
        assert again["glance"]["country"]["widening"] is True
        assert "PIC" in again["glance"]["first_steps"][0]


async def test_a_profile_is_returned_only_to_its_owner(clean_db):
    async with signed_in_client() as owner:
        assert (await owner.put("/api/startups/profile", json=PROFILE)).status_code == 200
    async with signed_in_client() as other:
        assert (await other.get("/api/startups/profile")).json() == EMPTY_VIEW
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as anon:
        assert (await anon.get("/api/startups/profile")).status_code == 401
        assert (await anon.put("/api/startups/profile", json=PROFILE)).status_code == 401


async def test_a_wrong_profile_field_is_refused_with_its_own_message(clean_db):
    async with signed_in_client() as owner:
        resp = await owner.put("/api/startups/profile", json={**PROFILE, "trl": 12})
        assert resp.status_code == 422
        assert resp.json() == {
            "error": "user_input_error",
            "message": "The technology readiness level is a number from 1 to 9.",
            "field": "trl",
        }
        assert (await owner.get("/api/startups/profile")).json()["profile"] is None


async def test_the_country_list_is_public_and_marks_status_and_widening(clean_db):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as anon:
        countries = (await anon.get("/api/startups/countries")).json()
    by_name = {c["country"]: c for c in countries}
    assert (by_name["Poland"]["status"], by_name["Poland"]["widening"]) == ("MS", True)
    assert by_name["Norway"]["status"] == "AC"


def test_the_sme_hint_asks_only_for_what_is_missing():
    assert "team size" not in sme_status(12, None, None).text
    assert "team size" in sme_status(None, 1_000_000, None).text


def test_one_missing_financial_figure_never_rules_a_startup_out():
    # turnover above €50M, but the balance-sheet total may still be ≤ €43M
    assert sme_status(100, 60_000_000, None).size == "check"
    assert "balance-sheet total" in sme_status(100, 60_000_000, None).text
    # an SME for sure (≤ €10M turnover); a balance sheet ≤ €2M could make it micro
    result = sme_status(9, 3_000_000, None)
    assert result.size == "small"
    assert "balance-sheet total" in result.text


def test_pillar_ii_only_associated_countries_say_so():
    for country in ("Canada", "Republic of Korea", "New Zealand"):
        assert "Pillar II" in country_status(country).text
    assert "Pillar II" not in country_status("Norway").text
