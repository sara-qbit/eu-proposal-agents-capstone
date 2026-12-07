from datetime import date

import httpx
import pytest
import respx

from app.clients.funding_tenders import (
    FundingTendersClient,
    action_type,
    html_to_text,
    parse_topic,
    split_description,
)
from app.errors import ExternalAPIError
from tests.conftest import load_fixture

TODAY = date(2026, 11, 17)
SEARCH_URL = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"


def current_record():
    results = load_fixture("portal_search.json")["results"]
    return next(r["metadata"] for r in results if r["metadata"].get("descriptionByte"))


def test_parse_current_topic():
    call = parse_topic(current_record(), TODAY)
    assert call.id == "HORIZON-CL3-2027-02-CS-ECCC-01"
    assert call.programme == "HORIZON"
    assert call.action_type == "RIA"
    assert call.cluster == "3"
    assert call.status == "Forthcoming"  # opens 2 Mar 2027
    assert call.deadline == date(2027, 9, 15)
    assert call.deadline_text == "15 Sep 2027"
    assert "real-time cyber threat detection" in call.expected_outcome
    assert call.scope.startswith("Artificial Intelligence is increasingly utilised")
    assert "Admissibility" in call.conditions
    # the readable topic page, not the Portal's data file (it answers "Not Found")
    assert call.url == (
        "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/"
        "topic-details/HORIZON-CL3-2027-02-CS-ECCC-01"
    )


def test_a_stored_call_with_a_data_file_link_opens_the_topic_page():
    from app.domain.calls import Call

    old = (
        "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/PHC-30-2015.json"
    )
    call = Call(id="PHC-30-2015", programme="H2020", title="Old call", url=old)
    assert call.url == (
        "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/"
        "topic-details/PHC-30-2015"
    )


def test_stale_open_record_is_closed():
    results = load_fixture("portal_search.json")["results"]
    stale = results[0]["metadata"]
    call = parse_topic(stale, TODAY)
    assert call.status == "Closed"


def test_helpers():
    assert action_type(["HORIZON Innovation Actions"]) == "IA"
    assert action_type(["HORIZON Coordination and Support Actions"]) == "CSA"
    assert html_to_text("<p>A &amp; B</p><ul><li>x</li></ul>") == "A & B\n• x"
    sections = split_description(
        '<p class="topicdescriptionkind">Expected Outcome:</p><p>One</p>'
        '<p class="topicdescriptionkind">Scope:</p><p>Two</p>'
    )
    assert sections == {"expected outcome": "One", "scope": "Two"}


@respx.mock
async def test_current_calls_cached_and_filtered(clean_db):
    route = respx.post(SEARCH_URL).mock(
        return_value=httpx.Response(200, json=load_fixture("portal_search.json"))
    )
    client = FundingTendersClient()
    calls = await client.current_calls(today=TODAY)
    assert [c.id for c in calls] == ["HORIZON-CL3-2027-02-CS-ECCC-01"]
    pages_fetched = route.call_count  # totalResults 387 -> 4 pages of 100
    assert pages_fetched == 4
    await client.current_calls(today=TODAY)
    assert route.call_count == pages_fetched  # second time from the PostgreSQL cache


@respx.mock
async def test_portal_down_raises_external_api_error(clean_db):
    respx.post(SEARCH_URL).mock(return_value=httpx.Response(503))
    with pytest.raises(ExternalAPIError) as err:
        await FundingTendersClient().current_calls(today=TODAY)
    assert err.value.user_message == "The EU Portal is not responding; showing example calls."
