from app.agents.eligibility import evaluate
from app.domain.calls import RequiredType, Rules
from app.domain.rules_table import EXAMPLE_CALLS, GENERAL
from app.domain.workspace import Partner, Workspace


def default_partners() -> list[Partner]:
    return Workspace().partners


def by_title(result, title):
    return [c for c in result.checks if c.title == title]


def test_default_consortium_passes_general_ria_rules():
    result = evaluate(GENERAL["gen-RIA"]["rules"], default_partners())
    assert result.ok
    assert by_title(result, "Consortium composition")[0].detail == (
        "3 eligible organisations from 3 different EU or associated countries."
    )


def test_member_states_only_call_fails_with_associated_partner():
    c6 = next(c for c in EXAMPLE_CALLS if c.id == "c6")
    result = evaluate(c6.example_rules, default_partners())
    assert not result.ok
    assert result.issue == "too few eligible partners"
    assert by_title(result, "Only EU Member States")[0].detail == (
        "Partner 3 (Norway) can’t take part in this call."
    )


def test_partner_name_is_used_in_messages():
    partners = default_partners()
    partners[2].name = "University of Oslo"
    c6 = next(c for c in EXAMPLE_CALLS if c.id == "c6")
    result = evaluate(c6.example_rules, partners)
    assert "University of Oslo (Norway)" in by_title(result, "Only EU Member States")[0].detail


def test_required_partner_type_missing():
    rules = Rules(require=[RequiredType(types=["PUB"], label="a clinical partner (public body)")])
    result = evaluate(rules, default_partners())
    assert not result.ok
    assert result.issue == "missing a clinical partner"


def test_gep_missing_fails():
    partners = default_partners()
    partners[0].gep = False
    result = evaluate(GENERAL["gen-RIA"]["rules"], partners)
    assert not result.ok
    assert by_title(result, "Gender Equality Plan")[0].detail == "Needed for: Partner 1 (Germany)."


def test_closed_call_is_closed():
    c9 = next(c for c in EXAMPLE_CALLS if c.id == "c9")
    result = evaluate(c9.example_rules, default_partners())
    assert result.closed and not result.ok and result.checks == []


def test_other_country_gives_funding_warning_and_uncertain_rules_warn():
    partners = default_partners() + [Partner(id=4, country="USA", status="OTHER", type="COMP")]
    rules = GENERAL["gen-RIA"]["rules"].model_copy(update={"uncertain": ["Quote from the call"]})
    result = evaluate(rules, partners)
    assert result.ok
    assert by_title(result, "Funding for other countries")[0].status == "warn"
    assert by_title(result, "Check this condition yourself")[0].detail == "Quote from the call"


def test_missing_country_warns():
    partners = default_partners()
    partners[1].country = ""
    result = evaluate(GENERAL["gen-CSA"]["rules"], partners)
    assert by_title(result, "Missing details")


def test_only_beneficiaries_count_towards_the_consortium_composition():
    """C47: affiliated entities and associated partners do not count (Horizon Europe rules)."""
    partners = default_partners()
    partners[1].role = "affiliated"
    partners[1].affiliated_to = partners[0].id
    partners[2].role = "associated"
    result = evaluate(GENERAL["gen-RIA"]["rules"], partners)
    assert not result.ok
    assert result.issue == "too few eligible partners"
    assert by_title(result, "Consortium composition")[0].detail.endswith(
        "You have 1 eligible from 1 country."
    )
