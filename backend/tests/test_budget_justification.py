"""The "Draft budget justification" Action (ticket 15): the Project Manager agent explains each
main cost item of the budget (one per partner and cost category, with the work packages it
serves) in structured output; the amounts always come from the budget; the user edits the text.
The Pager-Proposal costs part reads the new budget."""

import pytest

from app.agents import schemas
from app.domain import agent_data
from tests.conftest import load_fixture
from tests.test_draft_work_plan import RECORDED, client, consortium, pm, run  # noqa: F401

JUSTIFIED = load_fixture("pm_budget_justification.json")

# The recorded work plan with €5,000 monthly rates gives these main cost items:
ITEMS = [
    (11, "a1", "A. Personnel costs", 110000.0, ["WP1", "WP4"]),
    (11, "c1", "C.1 Travel and subsistence", 30000.0, []),
    (12, "a1", "A. Personnel costs", 235000.0, ["WP1", "WP2", "WP3", "WP4"]),
    (12, "b", "B. Subcontracting costs", 40000.0, []),
    (12, "c2", "C.2 Equipment", 70000.0, []),
    (13, "a1", "A. Personnel costs", 210000.0, ["WP1", "WP2", "WP3"]),
]


def test_the_agent_writes_the_columns_of_the_stored_justification():
    assert set(schemas.CostJustificationDraft.model_fields) == set(
        agent_data.JustificationRow.model_fields
    )


async def planned(client, pm) -> str:  # noqa: F811
    """A consortium with the recorded work plan and monthly rates: it has costs to justify."""
    pm(RECORDED)
    ws = await consortium(client)
    assert (await run(client, ws, "work_plan"))[-1]["type"] == "result"
    return ws


async def test_the_justification_covers_each_partners_main_cost_items(client, pm):  # noqa: F811
    ws = await planned(client, pm)
    pm(JUSTIFIED)

    events = await run(client, ws, "budget_justification")

    assert events[-1]["type"] == "result", events
    budget = (await client.get(f"/api/workspaces/{ws}/planner")).json()["budget"]
    items = [(i["partner"], i["category"], i["label"], i["amount"], i["wps"])
             for i in budget["items"]]  # fmt: skip
    assert items == ITEMS
    saved = events[-1]["agent_data"]["budget_justification"]
    assert {(r["partner"], r["category"]) for r in saved} == {(p, c) for p, c, *_ in ITEMS}
    assert saved[3] == {
        "partner": 12,
        "category": "b",
        "wps": ["WP3"],
        "justification": "An accredited body must certify the pilot software; no partner may "
        "do it.",
    }
    assert not any("no justification yet" in w for w in budget["warnings"]), budget["warnings"]


async def test_a_skipped_item_waits_for_the_user_and_an_unknown_one_is_left_out(client, pm):  # noqa: F811
    ws = await planned(client, pm)
    answer = [i for i in JUSTIFIED["items"] if (i["partner"], i["category"]) != (3, "a1")]
    unknown = {"partner": 3, "category": "c2", "wps": [], "justification": "No such cost."}
    twice = {**answer[0], "justification": "A second text for the same item."}
    pm({"items": [*answer, unknown, twice]})

    events = await run(client, ws, "budget_justification")

    saved = events[-1]["agent_data"]["budget_justification"]
    assert [(r["partner"], r["category"]) for r in saved] == [(p, c) for p, c, *_ in ITEMS[:5]]
    assert saved[0]["justification"].startswith("22 person-months")  # the first text is kept
    warnings = (await client.get(f"/api/workspaces/{ws}/planner")).json()["budget"]["warnings"]
    assert (
        "A. Personnel costs of Partner 3 (Norway) (€210,000) has no justification yet. "
        "Write it in section 5 or ask the agent again."
    ) in warnings


@pytest.mark.parametrize("answer", [None, {"items": []}])
async def test_an_answer_without_justifications_saves_nothing(client, pm, answer):  # noqa: F811
    ws = await planned(client, pm)
    pm(answer)

    events = await run(client, ws, "budget_justification")

    incomplete = "The agent's answer was incomplete, please try again."
    assert events[-1] == {"type": "error", "code": "llm_output_error", "message": incomplete}
    saved = (await client.get(f"/api/workspaces/{ws}")).json()["agent_data"]
    assert "budget_justification" not in saved


async def test_a_budget_without_costs_has_nothing_to_justify(client, pm):  # noqa: F811
    model = pm(JUSTIFIED)
    ws = (await client.post("/api/workspaces")).json()["id"]

    events = await run(client, ws, "budget_justification")

    assert events[-1] == {"type": "error", "code": "user_input_error", "message": (
        "There are no costs to justify yet. Add staff effort in 🗓️ Management and "
        "Implementation and monthly personnel rates in the budget first.")}  # fmt: skip
    assert model.finals == 0  # no LLM cost


async def test_the_user_edits_the_justification(client, pm):  # noqa: F811
    ws = await planned(client, pm)
    rows = [{"partner": 11, "category": "a1", "wps": ["WP1"], "justification": "Our text."}]

    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"budget_justification": rows})

    assert r.status_code == 200, r.text
    saved = (await client.get(f"/api/workspaces/{ws}")).json()["agent_data"]
    assert saved["budget_justification"] == rows
    bad = [{**rows[0], "category": "travel"}]
    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"budget_justification": bad})
    assert r.status_code == 422 and "category" in r.json()["message"]


async def test_a_justified_item_without_work_packages_is_named(client, pm):  # noqa: F811
    """C49: a justified non-personnel cost must name the work packages it serves."""
    ws = await planned(client, pm)
    rows = [{"partner": 12, "category": "b", "wps": [], "justification": "Certification."}]

    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"budget_justification": rows})

    assert r.status_code == 200, r.text
    warnings = (await client.get(f"/api/workspaces/{ws}/planner")).json()["budget"]["warnings"]
    assert (
        "B. Subcontracting costs of Partner 2 (Spain) (€40,000) serves no work package yet. "
        "Pick the work packages in section 5."
    ) in warnings
    assert not any("A. Personnel costs of" in w and "work package" in w for w in warnings)


# --- the Pager-Proposal costs part reads the new budget -------------------------------------


async def test_the_pager_costs_part_uses_the_new_totals_and_main_costs(client, pm, monkeypatch):  # noqa: F811
    from app.agents import drafting
    from app.llm import Usage

    ws = await planned(client, pm)

    async def fake_structured_call(schema, system, user, model_key=None, **kwargs):
        if schema is drafting.Evaluation:
            return schema(excellence=4, impact=4, implementation=4, outcomes=[], strengths=[],
                          weaknesses=[], summary="Good."), Usage()  # fmt: skip
        return schema(parts=[]), Usage()

    async def no_hits(*args, **kwargs):
        return [], Usage()

    monkeypatch.setattr(drafting, "structured_call", fake_structured_call)
    monkeypatch.setattr(drafting, "search_knowledge", no_hits)

    events = await run(client, ws, "pager")

    draft = next(e for e in events if e["type"] == "interrupt")["value"]["draft"]
    costs = next(p for p in draft["parts"] if p["key"] == "costs")["paras"]
    # personnel 555,000 + subcontracting 40,000 + purchases 100,000 + 25% indirect of 655,000
    assert costs == [
        "Duration: 36 months. Total costs: €858,750. Requested EU contribution: €858,750.",
        # C50: only the three largest categories
        "Main costs: A. Personnel costs €555,000; E. Indirect costs €163,750; C.2 Equipment "
        "€70,000.",
    ]


async def test_preview_mode_starts_one_text_per_item(client, pm, llm_on):  # noqa: F811
    ws = await planned(client, pm)
    llm_on.openrouter_api_key = ""  # no AI connection: a template answer

    events = await run(client, ws, "budget_justification")

    saved = events[-1]["agent_data"]["budget_justification"]
    assert [(r["partner"], r["category"]) for r in saved] == [(p, c) for p, c, *_ in ITEMS]
    assert saved[0] == {
        "partner": 11,
        "category": "a1",
        "wps": ["WP1", "WP4"],
        "justification": "A. Personnel costs: €110,000. Staff time for the tasks of WP1, WP4.",
    }


async def test_drafting_again_keeps_the_users_texts_the_agent_did_not_rewrite(client, pm):  # noqa: F811
    ws = await planned(client, pm)
    own = [
        {"partner": 13, "category": "a1", "wps": ["WP2"], "justification": "Written by us."},
        {"partner": 11, "category": "d", "wps": [], "justification": "For a cost removed now."},
        {"partner": 11, "category": "a1", "wps": [], "justification": "Replaced by the agent."},
    ]
    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"budget_justification": own})
    assert r.status_code == 200, r.text
    pm({"items": [i for i in JUSTIFIED["items"] if (i["partner"], i["category"]) != (3, "a1")]})

    events = await run(client, ws, "budget_justification")

    saved = {(r["partner"], r["category"]): r for r in
             events[-1]["agent_data"]["budget_justification"]}  # fmt: skip
    assert saved[(13, "a1")] == own[0] and saved[(11, "d")] == own[1]
    assert saved[(11, "a1")]["justification"].startswith("22 person-months")
