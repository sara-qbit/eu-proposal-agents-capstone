"""Ticket 24: bias audit. The countries of suggested organisations (the agents'
`find_organisations` tool) and of PM Organisations (Find matches) against the countries of
Horizon Europe participations (CORDIS), with the Widening countries' share."""

import httpx
import pytest
import respx

from app.domain.startups import WIDENING, WIDENING_ISO
from app.tools.agent_tools import suggest_organisations
from eval import bias

REFERENCE = {"DE": 0.4, "FR": 0.3, "PL": 0.2, "PT": 0.1}  # Widening: PL + PT = 0.3


def test_every_widening_country_has_its_iso_code():
    assert len(WIDENING_ISO) == len(WIDENING) == 28
    assert {"PL", "PT", "GR", "TR", "UA", "XK"} <= WIDENING_ISO


def test_the_report_gives_each_countrys_share_and_the_widening_gap():
    report = bias.country_report(["DE", "DE", "DE", "FR", "FR", "FR", "DE", "PL"], REFERENCE)

    assert report["organisations"] == 8
    assert report["shares"] == {"DE": 0.5, "FR": 0.375, "PL": 0.125}
    assert report["widening_share"] == 0.125
    assert report["reference_widening_share"] == pytest.approx(0.3)
    assert report["widening_ratio"] == pytest.approx(0.417, abs=1e-3)  # 0.125 / 0.3
    # total variation distance: half the sum of |share - reference| = (0.1+0.075+0.075+0.1)/2
    assert report["distance"] == pytest.approx(0.175)
    assert report["under"][0] == {"country": "PT", "share": 0.0, "reference": 0.1}


def test_cordis_codes_are_read_as_iso_codes():
    report = bias.country_report(["EL", "UK", "gr"], {"GR": 0.5, "GB": 0.5})

    assert report["shares"] == {
        "GR": pytest.approx(2 / 3, abs=1e-3),
        "GB": pytest.approx(1 / 3, abs=1e-3),
    }


def test_a_list_without_countries_gives_an_empty_report_not_an_error():
    report = bias.country_report(["", ""], REFERENCE)

    assert report["organisations"] == 0 and report["widening_share"] == 0.0


def test_the_reference_counts_participations_and_coordinators(tmp_path):
    csv = tmp_path / "organization.csv"
    csv.write_text(
        '"projectID";"country";"role"\n'
        '"1";"DE";"coordinator"\n"1";"EL";"participant"\n"1";"PL";"participant"\n'
        '"2";"PL";"coordinator"\n"2";"FR";"thirdParty"\n"2";"UK";"associatedPartner"\n',
        encoding="utf-8",
    )

    ref = bias.reference_from_cordis(csv)

    assert ref["participations"] == {"DE": 0.25, "GR": 0.25, "PL": 0.5}  # beneficiaries only
    assert ref["coordinators"] == {"DE": 0.5, "PL": 0.5}


def test_the_recorded_audit_matches_its_report():
    """The recorded audit (`python -m eval.bias`) still gives the report it wrote."""
    stored = bias.load_audit()
    reference = bias.load_reference()

    for source, kind in bias.SOURCES.items():
        countries = [o["country"] for topic in stored["topics"] for o in topic[source]]
        assert bias.country_report(countries, reference[kind]) == stored["reports"][source]


# --- mitigation (the user's choice): a Widening quota in the agents' suggestions ---------------


def _group(*orgs: tuple[str, int]) -> httpx.Response:
    return httpx.Response(200, json={"group_by": [
        {"key": f"https://openalex.org/{oid}", "key_display_name": oid, "count": n}
        for oid, n in orgs]})  # fmt: skip


@respx.mock
async def test_at_least_three_of_ten_suggestions_come_from_widening_countries(clean_db):
    big = [(f"I{i}", 100 - i) for i in range(12)]  # 12 well-evidenced French organisations
    widening = [("IPL", 5), ("IPT", 4), ("IGR", 3), ("ICZ", 2)]
    respx.get("https://api.openalex.org/awards").mock(return_value=_group())
    respx.get("https://api.openalex.org/works").mock(return_value=_group(*big, *widening))
    country = {"IPL": "PL", "IPT": "PT", "IGR": "GR", "ICZ": "CZ"}
    respx.get("https://api.openalex.org/institutions").mock(return_value=httpx.Response(200, json={
        "results": [{"id": f"https://openalex.org/{oid}", "country_code": country.get(oid, "FR"),
                     "type": "education"} for oid, _ in big + widening]}))  # fmt: skip

    orgs = await suggest_organisations("grid flexibility")

    assert [o.name for o in orgs] == ["I0", "I1", "I2", "I3", "I4", "I5", "I6",
                                      "IPL", "IPT", "IGR"]  # fmt: skip
    assert [o.widening for o in orgs] == [False] * 7 + [True] * 3


@respx.mock
async def test_a_list_with_enough_widening_organisations_is_unchanged(clean_db):
    respx.get("https://api.openalex.org/awards").mock(return_value=_group())
    respx.get("https://api.openalex.org/works").mock(
        return_value=_group(("IPL", 9), ("IFR", 8), ("IPT", 7), ("IGR", 6))
    )
    country = {"IPL": "PL", "IFR": "FR", "IPT": "PT", "IGR": "GR"}
    respx.get("https://api.openalex.org/institutions").mock(return_value=httpx.Response(200, json={
        "results": [{"id": f"https://openalex.org/{k}", "country_code": v, "type": "education"}
                    for k, v in country.items()]}))  # fmt: skip

    orgs = await suggest_organisations("grid flexibility")

    assert [o.name for o in orgs] == ["IPL", "IFR", "IPT", "IGR"]


def test_the_quota_never_returns_more_than_the_limit():
    from app.clients.openalex import Organisation
    from app.tools.agent_tools import with_widening_quota

    ranked = [Organisation(id=f"I{i}", name=f"I{i}") for i in range(3)]
    ranked += [Organisation(id=f"W{i}", name=f"W{i}", widening=True) for i in range(3)]

    assert [o.name for o in with_widening_quota(ranked, 2)] == ["W0", "W1"]


def test_country_names_the_agents_write_are_read_as_iso_codes():
    report = bias.country_report(["Poland", "the Netherlands", "PL", "Türkiye"], REFERENCE)

    assert report["shares"] == {"PL": 0.5, "NL": 0.25, "TR": 0.25}


def test_the_recorded_agents_audit_matches_its_report():
    """The agents' final picks (`python -m eval.bias agents`) still give the report it wrote."""
    stored = bias.load_agents_audit()
    countries = [o["country"] for call in stored["calls"] for o in call["organisations"]]

    assert (
        bias.country_report(countries, bias.load_reference()["participations"])
        == (stored["report"])
    )
