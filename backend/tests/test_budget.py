"""🧾 Financial Administration/Budget (ticket 14): the budget follows the proposal form's
budget table (A personnel ... E indirect, h total, U funding rate, l maximum and m requested EU
contribution, o q r s income). Personnel = person-months (3.1f) x the partner's monthly rate;
subcontracting (3.1g) and purchase costs (3.1h) come from the section 3 tables."""

import pytest_asyncio

from app.db import repositories as repo
from app.domain.budget import budget
from app.domain.calls import Call
from app.domain.workspace import Partner, PartnerBudget, Workspace
from tests.conftest import signed_in_client


def call(programme="HORIZON", action="RIA", **kw) -> Call:
    return Call(id="TOPIC-1", title="A topic", programme=programme, action_type=action, **kw)


def workspace(partners, budgets=None, plan=None, **kw) -> Workspace:
    ws = Workspace(
        partners=[Partner(**p) for p in partners],
        budget={k: PartnerBudget(**v) for k, v in (budgets or {}).items()},
        **kw,
    )
    if plan is not None:
        ws.agent_data["work_plan"] = plan
    return ws


UNI = {"id": 1, "name": "Uni", "country": "Germany", "type": "HE"}
SME = {"id": 2, "name": "Acme", "country": "Spain", "type": "SME"}
LAB = {"id": 3, "name": "Lab", "country": "Norway", "type": "RES"}


def test_a_ria_partner_is_funded_at_100_percent_and_indirect_costs_leave_out_subcontracting():
    plan = {
        "effort": {"WP1": {"1": 6}, "WP2": {"1": 4}},
        "subcontracting": [{"partner": 1, "task": "Survey", "cost": 20000}],
        "purchases": [{"partner": 1, "category": "travel", "cost": 10000}],
    }
    ws = workspace([UNI], {"1": {"rate": 5000}}, plan)

    row = budget(ws, call()).rows[0]

    assert (row.person_months, row.a1, row.b, row.c1) == (10, 50000, 20000, 10000)
    assert row.e == 15000  # 25% of 50,000 + 10,000; the 20,000 subcontracting is left out
    assert row.h == 95000
    assert (row.u, row.l, row.m) == (100, 95000, 95000)


def test_an_ia_funds_a_for_profit_partner_at_70_and_a_non_profit_one_at_100_percent():
    plan = {"effort": {"WP1": {"1": 10, "2": 10, "3": 10}}}
    rates = {"1": {"rate": 6000}, "2": {"rate": 6000}, "3": {"rate": 6000, "nonprofit": False}}
    ws = workspace([UNI, SME, LAB], rates, plan)

    rows = budget(ws, call(action="IA")).rows

    assert [r.u for r in rows] == [100, 70, 70]  # the Lab says it is not non-profit
    assert rows[1].h == 75000  # 60,000 personnel + 25% indirect
    assert rows[1].l == 52500


def test_digital_europe_and_cef_use_the_rates_of_the_funding_rules_table():
    plan = {"effort": {"WP1": {"1": 10}}}
    ws = workspace([UNI], {"1": {"rate": 5000}}, plan)

    for programme, action in (("DIGITAL", "Simple Grant"), ("CEF", "Works")):
        row = budget(ws, call(programme, action)).rows[0]
        assert row.e == 3500  # 7% flat rate
        assert (row.h, row.u, row.l) == (53500, 50, 26750)


def test_other_cost_categories_count_for_indirect_costs_except_financial_support():
    plan = {"effort": {}}
    ws = workspace([UNI], {"1": {"other": {"d1": 40000, "d2": 10000, "d8": 2000}}}, plan)

    row = budget(ws, call()).rows[0]

    assert row.d == 52000
    assert row.e == 3000  # 25% of D.2 + D.8; D.1 financial support to third parties is left out


def test_rows_follow_the_form_affiliated_entities_under_their_beneficiary_associated_last():
    partners = [
        {**UNI},
        {"id": 7, "name": "Partner", "country": "Argentina", "type": "COMP", "role": "associated"},
        {**SME},
        {"id": 9, "name": "Acme Labs", "country": "Spain", "type": "SME", "role": "affiliated",
         "affiliated_to": 1},
    ]  # fmt: skip
    plan = {"effort": {"WP1": {"2": 5, "4": 5}}}  # partner numbers: the associated is number 2
    ws = workspace(partners, {"7": {"rate": 5000, "own": 1000}, "9": {"rate": 5000}}, plan)

    out = budget(ws, call())

    assert [(r.id, r.no) for r in out.rows] == [(1, 1), (9, None), (2, 2), (7, None)]
    associated = out.rows[3]
    assert associated.crossed and (associated.a1, associated.h, associated.m) == (0, 0, 0)
    assert associated.r == 1000 and associated.s == 1000  # only its income is filled in
    assert out.rows[1].h == 31250  # the affiliated entity has its own costs
    assert any("Partner (Argentina) is an associated partner" in w for w in out.warnings)


def test_requested_contribution_and_income_balance_the_costs():
    plan = {"effort": {"WP1": {"1": 10, "2": 10}}}
    budgets = {
        "1": {"rate": 4000, "requested": 30000, "income": 2000},  # rest: own resources
        "2": {"rate": 4000, "requested": 99999999, "own": 100},  # above the maximum
    }
    rows = budget(workspace([UNI, SME], budgets, plan), call(action="IA")).rows

    assert (rows[0].h, rows[0].m, rows[0].o, rows[0].r, rows[0].s) == (
        50000, 30000, 2000, 18000, 50000
    )  # fmt: skip
    assert rows[1].m == rows[1].l == 35000  # never above the maximum
    assert rows[1].own_contribution == 15000


def test_totals_and_the_check_against_the_call_budget():
    plan = {"effort": {"WP1": {"1": 100, "2": 100}}}
    ws = workspace([UNI, SME], {"1": {"rate": 8000}, "2": {"rate": 8000}}, plan)

    fits = budget(ws, call(budget_max=3e6, budget_text="€2–3M"))
    over = budget(ws, call(budget_max=1e6, budget_text="€1M"))

    assert (fits.total.h, fits.total.m, fits.total.own_contribution) == (2e6, 2e6, 0)
    assert fits.within_call
    assert fits.call_msg == "Your EU contribution fits this call’s €2–3M per project."
    assert not over.within_call
    assert over.call_msg == (
        "Your EU contribution (€2,000,000) is above this call’s €1M per project. "
        "Reduce costs or check the topic text."
    )
    general = budget(ws, None)
    assert general.call_msg == "Pick a specific call to compare with its budget per project."


def test_warnings_for_effort_without_a_rate_a_rate_without_effort_and_unbalanced_shares():
    plan = {"effort": {"WP1": {"1": 200, "2": 10}}}
    ws = workspace(
        [UNI, SME, LAB],
        {"1": {"rate": 5000, "pic": "999999999"}, "3": {"rate": 20000}},
        plan,
    )

    warnings = budget(ws, call()).warnings

    assert "Acme (Spain) has 10 person-months in table 3.1f but no monthly personnel rate yet." in (
        warnings
    )
    assert (
        "Lab (Norway) has a monthly personnel rate but no person-months in table 3.1f, "
        "so its personnel costs are €0."
    ) in warnings
    assert (
        "Check the monthly personnel rate of Lab (Norway) (€20,000): most Horizon Europe "
        "budgets use €3,000–€15,000 per person-month."
    ) in warnings
    assert "Uni (Germany) has 100% of the total costs. Evaluators look for a balanced budget." in (
        warnings
    )
    assert "Register a PIC for Acme (Spain), Lab (Norway) before you submit." in warnings


def test_a_closed_call_has_no_budget_planning():
    out = budget(workspace([UNI]), call("H2020", "IA", status="Closed"))
    assert out.closed and out.rows == []


def test_general_information_comes_from_the_selected_call():
    c = call(action="IA", call_identifier="HORIZON-CL5-2027-D3-01")

    info = budget(workspace([UNI]), c).general

    assert info.topic == "TOPIC-1: A topic"
    assert (info.call, info.action, info.mga) == (
        "HORIZON-CL5-2027-D3-01", "IA", "Horizon Europe General Model Grant Agreement"
    )  # fmt: skip
    assert budget(workspace([UNI], target="gen-CSA"), None).general.action == "CSA"


# --- through the API -----------------------------------------------------------------------


@pytest_asyncio.fixture
async def client(clean_db):
    async with signed_in_client() as c:
        yield c


async def test_old_cost_data_moves_into_the_budget_and_the_section_3_tables(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    ws = await repo.get_workspace(ws_id)
    ws.agent_data["work_plan"] = {"effort": {"WP1": {"1": 60, "2": 20}}}
    ws.agent_data["active_call"] = ws.target
    stored = ws.model_dump(mode="json")
    stored["costs"] = {  # the old Funding Rules planner, as an old Workspace stored it
        "1": {"personnel": 600000, "other": 80000, "sub": 0},
        "2": {"personnel": 400000, "other": 0, "sub": 50000},
        "3": {"personnel": 500000, "other": 0, "sub": 0},  # no effort: no rate can be derived
    }
    ws = repo.Workspace.model_validate(stored)
    await repo.save_workspace(ws)

    saved = (await client.get(f"/api/workspaces/{ws_id}")).json()

    assert saved["costs"] == {}
    assert saved["budget"]["1"]["rate"] == 10000  # 600,000 / 60 person-months
    assert saved["budget"]["2"]["rate"] == 20000
    plan = saved["agent_data"]["work_plan"]
    assert plan["purchases"] == [
        {"partner": 1, "category": "goods", "cost": 80000,
         "justification": "From the earlier budget planner"}
    ]  # fmt: skip
    assert plan["subcontracting"] == [
        {"partner": 2, "task": "From the earlier budget planner", "cost": 50000,
         "justification": ""}
    ]  # fmt: skip
    note = saved["agent_data"]["budget_repaired"]
    assert "Partner 3 (Norway)" in note and "€500,000" in note
    assert saved["agent_data"]["budget_set_aside"] == [{"partner": 3, "personnel": 500000}]


async def test_the_planner_serves_the_budget_totals_and_the_call_check(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    partners = [{**UNI}, {**SME}]
    r = await client.patch(f"/api/workspaces/{ws_id}", json={
        "target": "c1",  # example call: RIA, €6–8M per project
        "partners": partners,
        "budget": {"1": {"rate": 5000}, "2": {"rate": 5000, "other": {"d2": 4000}}},
    })  # fmt: skip
    assert r.status_code == 200, r.text
    plan = {
        "effort": {"WP1": {"1": 10, "2": 4}},
        "purchases": [{"partner": 2, "category": "equipment", "cost": 16000}],
    }
    await client.patch(f"/api/workspaces/{ws_id}/agent-data", json={"work_plan": plan})

    out = (await client.get(f"/api/workspaces/{ws_id}/planner")).json()

    b = out["budget"]
    assert [(row["no"], row["h"]) for row in b["rows"]] == [(1, 62500), (2, 50000)]
    assert (b["total"]["h"], b["total"]["m"]) == (112500, 112500)
    assert (
        b["within_call"]
        and b["call_msg"] == "Your EU contribution fits this call’s €6–8M per project."
    )  # noqa: E501
    assert (out["total_costs"], out["total_eu"]) == (112500, 112500)
    # C41: the 3.1h flag reads personnel costs from effort x rate (4 x 5,000 = 20,000)
    assert (
        "Table 3.1h is required for Acme (Spain): its purchase costs (€16,000) are over 15% of "
        "its personnel costs (€20,000). Justify each cost there."
    ) in out["tips"]


async def test_a_budget_save_clears_the_migration_note(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    ws = await repo.get_workspace(ws_id)
    ws.agent_data["budget_repaired"] = "moved"
    await repo.save_workspace(ws)

    await client.patch(f"/api/workspaces/{ws_id}", json={"budget": {"1": {"rate": 4000}}})

    assert "budget_repaired" not in (await repo.get_workspace(ws_id)).agent_data


async def test_removing_a_partner_keeps_every_other_partners_effort(client):
    """C42: table 3.1f keys effort by partner number; removing partner 2 must not give its
    effort to the partner that becomes number 2."""
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    await client.patch(f"/api/workspaces/{ws_id}", json={"partners": [UNI, SME, LAB]})
    plan = {"effort": {"WP1": {"1": 5, "2": 6, "3": 7}, "WP2": {"3": 2}}}
    await client.patch(f"/api/workspaces/{ws_id}/agent-data", json={"work_plan": plan})

    r = await client.patch(f"/api/workspaces/{ws_id}", json={"partners": [UNI, LAB]})

    assert r.status_code == 200, r.text
    data = (await repo.get_workspace(ws_id)).agent_data
    assert data["work_plan"]["effort"] == {"WP1": {"1": 5, "2": 7}, "WP2": {"2": 2}}
    assert data["work_plan_set_aside"] == [
        {"where": "effort › WP1 › removed partner Acme (Spain)", "value": 6}
    ]


async def test_a_proposal_title_over_200_characters_is_refused(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]

    r = await client.patch(f"/api/workspaces/{ws_id}", json={"title": "x" * 201})

    assert r.status_code == 422
    assert "The proposal title is too long" in r.json()["message"]


def test_the_name_column_shows_the_name_without_the_country():
    rows = budget(workspace([UNI, {"id": 5, "country": "Italy"}]), call()).rows
    assert [(r.legal_name, r.country) for r in rows] == [("Uni", "Germany"), ("Partner 2", "Italy")]


def test_income_above_the_costs_and_a_request_above_the_maximum_are_reported():
    plan = {"effort": {"WP1": {"1": 10}}}
    ws = workspace([UNI], {"1": {"rate": 4000, "income": 60000, "requested": 90000}}, plan)

    out = budget(ws, call())

    assert out.rows[0].s == 110000  # m 50,000 + o 60,000; own resources are 0
    assert (
        "The total income of Uni (Germany) (€110,000) differs from its total costs (€50,000). "
        "Adjust its own resources (r)."
    ) in out.warnings
    assert (
        "The requested EU contribution of Uni (Germany) (€90,000) is above its maximum "
        "(€50,000), so the maximum is used."
    ) in out.warnings


def test_an_associated_partner_has_no_personnel_costs_for_the_purchase_table_check():
    from app.domain.budget import personnel_costs

    partner = {**SME, "role": "associated"}
    ws = workspace([UNI, partner], {"2": {"rate": 5000}}, {"effort": {"WP1": {"2": 10}}})

    assert personnel_costs(ws)[2] == 0


def test_an_empty_acronym_is_reported_because_the_form_requires_one():
    message = "Enter the proposal's acronym in General information: the form requires one."

    assert message in budget(workspace([UNI]), call()).warnings
    assert message not in budget(workspace([UNI], acronym="GRIDX"), call()).warnings


# --- C67: unnamed partners are labelled by their beneficiary number ---------------------------


def test_unnamed_partners_are_labelled_by_beneficiary_number_and_role():
    from app.domain.workspace import partner_label

    partners = [Partner(**p) for p in [
        UNI,
        {"id": 2, "country": "France", "role": "affiliated", "affiliated_to": 1},
        {"id": 3, "country": "Spain"},
        {"id": 4, "country": "Italy", "role": "affiliated", "affiliated_to": 3},
        {"id": 5, "country": "Malta", "role": "affiliated", "affiliated_to": 3},
        {"id": 6, "country": "Norway", "role": "associated"},
        {"id": 7, "country": "Greece", "role": "affiliated", "affiliated_to": None},
    ]]  # fmt: skip

    assert [partner_label(partners, p) for p in partners] == [
        "Uni (Germany)",
        "Affiliated entity of Uni (France)",
        "Partner 2 (Spain)",  # the second beneficiary, as in the budget's "No" column
        "Affiliated entity 1 of Partner 2 (Italy)",
        "Affiliated entity 2 of Partner 2 (Malta)",
        "Associated partner 1 (Norway)",
        "Affiliated entity (Greece)",  # no beneficiary picked yet
    ]


def test_the_budget_asks_for_the_legal_name_of_an_unnamed_partner():
    ws = workspace([UNI, {"id": 2, "country": "France", "role": "affiliated", "affiliated_to": 1},
                    {"id": 3, "country": "Spain"}])  # fmt: skip

    result = budget(ws, call())

    assert [(r.no, r.legal_name) for r in result.rows] == [
        (1, "Uni"), (None, "Affiliated entity of Uni"), (2, "Partner 2")]  # fmt: skip
    asks = [w for w in result.warnings if "legal name" in w]
    assert asks == [
        "Give Affiliated entity of Uni (France) its legal name: the budget form lists each "
        "partner by its legal name.",
        "Give Partner 2 (Spain) its legal name: the budget form lists each partner by its "
        "legal name.",
    ]
