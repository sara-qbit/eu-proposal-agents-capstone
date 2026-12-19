"""v1.6: the TRL comes from the call, never a guess."""

from app.agents.call_rules import Target
from app.agents.context import build_context
from app.domain.calls import Call, Rules
from app.domain.trl import effective_trl, read_call_trl
from app.domain.workspace import Workspace


def call(conditions: str = "", expected: str = "", scope: str = "") -> Call:
    return Call(id="HORIZON-T-01", programme="HORIZON", title="Test call",
                conditions=conditions, expected_outcome=expected, scope=scope)  # fmt: skip


def target(c: Call | None) -> Target:
    return Target(id=c.id if c else "gen-RIA", title="Test call", meta="RIA", rules=Rules(), call=c)


# --- reading the TRL from the call text -----------------------------------------------------


def test_trl_range_from_the_conditions():
    c = call(conditions="Technology Readiness Level: Activities are expected to achieve TRL 5-6 by "
             "the end of the project – see General Annex B.")  # fmt: skip
    t = read_call_trl(c)
    assert (t.low, t.high, t.start) == (5, 6, None)
    assert "achieve TRL 5-6" in t.quote


def test_single_trl_and_from_to():
    assert read_call_trl(call(scope="Activities should reach TRL 4 by the end.")).high == 4
    t = read_call_trl(call(expected="The work will move the solution from TRL 3 to TRL 5."))
    assert (t.start, t.low, t.high) == (3, 5, 5)


def test_no_trl_when_the_call_does_not_state_one():
    c = call(conditions="Described in Annex B of the General Annexes. TRL definitions: see Annex B.",  # noqa: E501
             expected="A roadmap for frontier AI models for health.")  # fmt: skip
    assert read_call_trl(c) is None
    assert read_call_trl(None) is None


# --- the TRL the agents use -----------------------------------------------------------------


def test_call_trl_wins_over_the_default():
    c = call(conditions="Activities are expected to achieve TRL 6 by the end of the project.")
    e = effective_trl(Workspace(), c)
    assert (e.source, e.target, e.start) == ("call", 6, None)


def test_user_target_is_kept_inside_the_call_range():
    c = call(conditions="Activities are expected to achieve TRL 5-6 by the end of the project.")
    ws = Workspace(trl_initial=2, trl_target=4, trl_set_by_user=True)
    e = effective_trl(ws, c)
    assert (e.source, e.target, e.start) == ("call", 5, 2)


def test_no_trl_without_call_or_user():
    e = effective_trl(Workspace(), call(scope="A roadmap."))
    assert e.source == "none" and e.target is None


def test_own_estimate_when_the_call_states_none():
    ws = Workspace(trl_initial=3, trl_target=5, trl_set_by_user=True)
    e = effective_trl(ws, call(scope="A roadmap."))
    assert (e.source, e.start, e.target) == ("user", 3, 5)


def test_context_never_invents_a_trl():
    text = build_context(Workspace(), target(call(scope="A roadmap.")), [])
    assert "does not state a TRL" in text
    assert "TRL 3" not in text and "TRL 5" not in text


def test_context_quotes_the_call_trl():
    c = call(conditions="Activities are expected to achieve TRL 5-6 by the end of the project.")
    text = build_context(Workspace(), target(c), [])
    assert "achieve TRL 5-6" in text and "TRL 6" in text


# --- the Work Programme's own TRL section (live Portal format) -------------------------------

TRL_SECTION = ('<p class="topicdescriptionkind">Expected Outcome:</p><p>Better materials.</p>'
               '<p class="topicdescriptionkind">Scope:</p><p>Develop modelling chains (TRL 5) for air '  # noqa: E501
               'quality.</p><p class="topicdescriptionkind">Technology Readiness Level - Technology '  # noqa: E501
               'readiness level expected from completed projects</p><p>Activities are expected to start '  # noqa: E501
               'at TRL 5 and achieve TRL 7 by the end of the project – see General Annex B.</p>')  # fmt: skip  # noqa: E501


def test_portal_topic_keeps_its_trl_section():
    from datetime import date

    from app.clients.funding_tenders import parse_topic

    meta = {"identifier": ["HORIZON-CL4-T-22"], "title": ["Advanced materials"],
            "descriptionByte": [TRL_SECTION], "frameworkProgramme": ["43108390"]}  # fmt: skip
    c = parse_topic(meta, date(2026, 11, 20))
    assert c is not None and "start at TRL 5 and achieve TRL 7" in c.trl_text
    t = read_call_trl(c)
    assert (t.start, t.low, t.high) == (5, 7, 7)


def test_start_range_and_achieve():
    c = call()
    c.trl_text = (
        "Activities are expected to start at TRL 4-5 and achieve TRL 6 by the end of the project."
    )
    t = read_call_trl(c)
    assert (t.start, t.high) == (4, 6)


def test_a_tool_trl_in_the_scope_is_not_the_project_trl():
    assert (
        read_call_trl(call(scope="Develop modelling chains with two-way nesting (TRL 5).")) is None
    )


def test_mission_topics_with_an_unnamed_trl_section():
    """Missions topics label the TRL box 'null' on the Portal; it must still be read."""
    from datetime import date

    from app.clients.funding_tenders import parse_topic

    raw = ('<p class="topicdescriptionkind">Expected Outcome:</p><p>Restored ocean basins.</p>'
           '<p class="topicdescriptionkind">Scope:</p><p>Demonstrate high TRL sensors.</p>'
           '<p class="topicdescriptionkind">null</p><div><p>Activities are expected to achieve '
           'TRL 6-8 by the end of the project – see General Annex B.</p></div>')  # fmt: skip
    meta = {"identifier": ["HORIZON-MISS-T-01"], "title": ["Ocean"], "descriptionByte": [raw],
            "frameworkProgramme": ["43108390"]}  # fmt: skip
    t = read_call_trl(parse_topic(meta, date(2026, 11, 20)))
    assert t is not None and (t.low, t.high) == (6, 8)


# --- v1.6.2: only regulations related to the call's own subject -------------------------------


def test_general_programme_rules_are_not_call_regulations():
    from app.agents.call_brief import drop_general_rules
    from app.agents.schemas import CallBrief, Regulation

    brief = CallBrief(expected_outcomes=[], scope_items=[], required_activities=[], linked_items=[],
                      cross_cutting=[], regulations=[
        Regulation(name="Horizon Europe Framework Programme (2021–2027), Regulation (EU) 2021/695", why="x"),  # noqa: E501
        Regulation(name="EU Financial Regulation 2024/2509", why="x"),
        Regulation(name="Decision of 7 July 2021 authorising lump-sum contributions", why="x"),
        Regulation(name="EU rules on classified and sensitive information (EUCI and SEN), as referenced in the General Annexes", why="x"),  # noqa: E501
        Regulation(name="Cybersecurity Act", why="certification of quantum-safe products"),
    ])  # fmt: skip  # noqa: E501
    assert [r.name for r in drop_general_rules(brief).regulations] == ["Cybersecurity Act"]


def test_no_fixed_example_regulation_in_agent_prompts():
    from pathlib import Path

    prompts = Path(__file__).parents[1] / "prompts"
    for name in ("call_brief.md", "scientific_excellence.md", "task_assess_idea.md"):
        assert "AI Act" not in (prompts / name).read_text(encoding="utf-8"), name


# --- v1.6.3: empty or half-filled table rows never crash the agents --------------------------


def test_context_survives_empty_rows_in_the_plans():
    ws = Workspace()
    ws.agent_data["impact_plan"] = {"outcomes": [{}, {"outcome": "EO1"}], "lead_users": [{}],
                                    "pathway": [{"kpi": "users"}], "dec": [{}]}  # fmt: skip
    ws.agent_data["work_plan"] = {"details": {"WP1": {"deliverables": [{}]}}, "risks": [{}]}
    text = build_context(ws, target(call(scope="A roadmap.")), [])
    assert "EO1" in text and "users" in text


# --- C81: the Expected Outcomes the partners chose ---------------------------------------------


def test_context_lists_only_the_chosen_expected_outcomes():
    ws = Workspace(agent_data={"chosen_outcomes": ["EO1: Secure PQC implementations", " "]})
    text = build_context(ws, target(call(expected="EO1 ... EO2 quantum hardness")), [])
    assert "Expected Outcomes the project addresses" in text
    assert "EO1: Secure PQC implementations" in text
    assert "never the call's other Expected Outcomes" in text


def test_context_without_chosen_outcomes_has_no_choice_line():
    text = build_context(Workspace(), target(call(expected="EO1 and EO2")), [])
    assert "Expected Outcomes the project addresses" not in text


def test_chosen_outcomes_must_be_a_list_of_text():
    import pytest

    from app.domain.agent_data import validate_patch
    from app.errors import UserInputError

    validate_patch({"chosen_outcomes": ["EO1: a", "EO3: c"]}, {})
    with pytest.raises(UserInputError):
        validate_patch({"chosen_outcomes": "EO1"}, {})


def test_impact_prompt_links_only_the_chosen_outcomes():
    from app.prompts import render

    assert "never add the call's other Expected Outcomes" in render("task_impact")


def test_every_agent_sees_each_partners_skills():
    from app.agents.actions import partner_list_text
    from app.domain.workspace import Partner

    ws = Workspace(partners=[Partner(id=1, country="DE", skills="post-quantum cryptography")])
    assert "skills and expertise: post-quantum cryptography" in build_context(ws, target(None), [])
    assert "post-quantum cryptography" in partner_list_text(ws)
