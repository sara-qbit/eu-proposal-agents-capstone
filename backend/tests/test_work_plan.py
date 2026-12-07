"""Management and Implementation in Part B section 3, part 1 (ticket 11): old work plans are
moved into the section 3 tables on load (also for shelved calls), and the Planner's pure rules
flag work packages without deliverables, months outside the duration and unlinked rows."""

import pytest_asyncio

from app.db import repositories as repo
from app.domain.agent_data import StoredWorkPlan, read_agent_data
from app.domain.work_plan import purchase_findings, section3_findings, staff_and_risk_findings
from tests.conftest import signed_in_client


@pytest_asyncio.fixture
async def client(clean_db):
    async with signed_in_client() as c:
        yield c


OLD_PLAN = {
    "details": {
        "WP1": {
            "objectives": ["Coordinate", "Report"],
            "deliverables": [{"code": "D1.1", "title": "Plan", "month": "3", "type": "Report"}],
            "milestones": [{"code": "MS1", "title": "Kick-off", "month": 1, "verification": "v"}],
            "effort": {"1": 12, "2": 3},
        },
        "WP2": {
            "objectives": [],
            "deliverables": [{"code": "D2.1", "title": "Model", "month": "soon", "colour": "red"}],
            "milestones": [],
            "effort": {"2": "lots", "1": "4.5"},
        },
    },
    "risks": [
        {
            "risk": "Delay",
            "likelihood": "low",
            "impact": "high",
            "work_package": "WP1",
            "mitigation": "Back-up",
        }
    ],  # fmt: skip
    "governance": "A steering board.",
}


async def test_an_old_workspace_appears_in_the_section_3_tables(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    ws = await repo.get_workspace(ws_id)
    ws.agent_data["work_plan"] = OLD_PLAN
    ws.agent_data["active_call"] = ws.target
    # a call shelved with the same old plan is migrated too (C5)
    shelved_wps = [w.model_dump() for w in ws.wps]
    ws.agent_data["by_call"] = {"OTHER-CALL": {"work_plan": OLD_PLAN, "wps": shelved_wps}}
    await repo.save_workspace(ws)

    r = await client.get(f"/api/workspaces/{ws_id}/agent-data")
    assert r.status_code == 200

    data = (await repo.get_workspace(ws_id)).agent_data
    for saved in (data, data["by_call"]["OTHER-CALL"]):
        plan = saved["work_plan"]
        assert read_agent_data("work_plan", plan)[1] == ""
        assert plan["descriptions"]["WP1"]["objectives"] == "Coordinate\nReport"
        assert [(d["number"], d["wp"], d["due_month"]) for d in plan["deliverables"]] == [
            ("D1.1", "WP1", 3),  # a month saved as text is a number now (C3)
            ("D2.1", "WP2", 0),
        ]
        assert plan["deliverables"][0]["lead"] == ws.wps[0].lead
        assert plan["milestones"] == [
            {"number": "MS1", "name": "Kick-off", "wps": ["WP1"], "due_month": 1,
             "verification": "v"}
        ]  # fmt: skip
        # old effort and risks are in tables 3.1f and 3.1e (C2)
        assert plan["effort"] == {"WP1": {"1": 12.0, "2": 3.0}, "WP2": {"1": 4.5}}
        assert plan["risks"] == [
            {"description": "Delay", "likelihood": "low", "severity": "high", "wps": ["WP1"],
             "mitigation": "Back-up"}
        ]  # fmt: skip
        assert plan["governance"] == "A steering board."
        assert plan["subcontracting"] == plan["purchases"] == [] and plan["capacity"] == ""
        # unknown or malformed values are kept aside and reported, never lost
        assert saved["work_plan_set_aside"] == [
            {"where": "details › WP2 › deliverables › 0 › colour", "value": "red"},
            {"where": "details › WP2 › deliverables › 0 › month", "value": "soon"},
            {"where": "details › WP2 › effort › 2", "value": "lots"},
        ]

    out = (await client.get(f"/api/workspaces/{ws_id}/planner")).json()
    note = next(t for t in out["tips"] if t.startswith("Some saved Management"))
    assert "3 items the tables cannot show were set aside" in note

    # the migrated plan saves again with an edit (C2), and the note goes
    plan = data["work_plan"]
    plan["deliverables"][1]["due_month"] = 9
    r = await client.patch(f"/api/workspaces/{ws_id}/agent-data", json={"work_plan": plan})
    assert r.status_code == 200
    out = (await client.get(f"/api/workspaces/{ws_id}/planner")).json()
    assert not any(t.startswith("Some saved Management") for t in out["tips"])


async def test_a_valid_work_plan_is_not_touched_on_load(client):
    ws_id = (await client.post("/api/workspaces")).json()["id"]
    plan = {"deliverables": [{"number": "D1.1", "wp": "WP1", "due_month": 3}]}
    await client.patch(f"/api/workspaces/{ws_id}/agent-data", json={"work_plan": plan})

    await client.get(f"/api/workspaces/{ws_id}/agent-data")

    data = (await repo.get_workspace(ws_id)).agent_data
    assert data["work_plan"] == plan and "work_plan_set_aside" not in data


def plan(**tables) -> StoredWorkPlan:
    return StoredWorkPlan.model_validate(tables)


def test_a_work_package_without_deliverable_is_flagged():
    good = plan(deliverables=[{"number": "D1.1", "wp": "WP1", "due_month": 6},
                              {"number": "D2.1", "wp": "WP2", "due_month": 12}])  # fmt: skip
    assert section3_findings(2, 36, good) == []

    bad = plan(deliverables=[{"number": "D1.1", "wp": "WP1", "due_month": 6}])
    assert section3_findings(2, 36, bad) == [
        "WP2 has no deliverable yet. Every work package needs at least one."
    ]


def test_months_outside_the_duration_are_flagged():
    bad = plan(
        deliverables=[{"number": "D1.1", "wp": "WP1", "due_month": 40}],
        milestones=[{"number": "MS1", "wps": ["WP1"], "due_month": 37}],
    )
    assert section3_findings(1, 36, bad) == [
        "D1.1 is due in M40, after the project's 36 months.",
        "MS1 is due in M37, after the project's 36 months.",
    ]
    ok = plan(
        deliverables=[{"number": "D1.1", "wp": "WP1", "due_month": 36}],
        milestones=[{"number": "MS1", "wps": ["WP1"], "due_month": 1}],
    )
    assert section3_findings(1, 36, ok) == []


def test_a_deliverable_or_milestone_without_work_package_is_flagged():
    bad = plan(
        deliverables=[{"number": "D1.1", "wp": "WP1", "due_month": 3},
                      {"number": "D9.1", "wp": "WP9", "due_month": 3},
                      {"name": "Orphan", "due_month": 3}],
        milestones=[{"number": "MS1", "wps": [], "due_month": 3}],
    )  # fmt: skip
    assert section3_findings(1, 36, bad) == [
        "D9.1 is not linked to a work package. Pick one in table 3.1c.",
        "Orphan is not linked to a work package. Pick one in table 3.1c.",
        "MS1 is not linked to a work package. Pick one in table 3.1d.",
    ]


def test_a_missing_due_month_is_flagged():
    assert section3_findings(1, 36, plan(deliverables=[{"name": "Plan", "wp": "WP1"}])) == [
        "Plan has no due month yet."
    ]


# --- ticket 12: staff effort (3.1f), critical risks (3.1e), purchase costs (3.1h) ---------------

PARTNERS = ["Partner 1 (Belgium)", "Partner 2 (Spain)"]


def test_a_risk_without_mitigation_is_flagged():
    good = plan(risks=[{"description": "Delay", "mitigation": "Back-up sites"}])
    assert staff_and_risk_findings(PARTNERS, [], good) == [
        "Partner 1 (Belgium), Partner 2 (Spain) has no effort (person-months) in any work package."
    ]
    bad = plan(risks=[{"description": "Delay", "mitigation": " "}, {}])
    assert staff_and_risk_findings([], [], bad) == [
        "Risk “Delay” has no mitigation yet. Say how you reduce it in table 3.1e.",
        "Risk 2 has no mitigation yet. Say how you reduce it in table 3.1e.",
    ]


def test_a_partner_without_effort_is_flagged():
    good = plan(effort={"WP1": {"1": 6, "2": 2}})
    assert staff_and_risk_findings(PARTNERS, [None], good) == []
    bad = plan(effort={"WP1": {"1": 6, "2": 0}, "WP9": {"2": 5}})  # WP9 is not in the plan
    assert staff_and_risk_findings(PARTNERS, [None], bad) == [
        "Partner 2 (Spain) has no effort (person-months) in any work package."
    ]


def test_a_work_package_lead_without_effort_in_it_is_flagged():
    good = plan(effort={"WP1": {"1": 6}, "WP2": {"2": 3}})
    assert staff_and_risk_findings(PARTNERS, [1, 2], good) == []
    bad = plan(effort={"WP1": {"1": 6, "2": 4}})
    assert staff_and_risk_findings(PARTNERS, [1, 2], bad) == [
        "The leader of WP2 has no person-months in it."
    ]


def test_the_purchase_table_is_flagged_when_the_form_requires_it():
    partners = [(10, "Partner 1 (Belgium)"), (20, "Partner 2 (Spain)")]
    purchases = plan(purchases=[{"partner": 10, "category": "equipment", "cost": 10_000},
                                {"partner": 10, "category": "travel", "cost": 6_000},
                                {"partner": 20, "category": "travel", "cost": 15_000}])  # fmt: skip
    # Partner 1: €16,000 > 15% of €100,000; Partner 2: €15,000 is exactly 15%: not required
    assert purchase_findings(partners, {10: 100_000, 20: 100_000}, purchases) == [
        "Table 3.1h is required for Partner 1 (Belgium): its purchase costs (€16,000) are over "
        "15% of its personnel costs (€100,000). Justify each cost there."
    ]
    assert purchase_findings(partners, {10: 200_000, 20: 100_000}, purchases) == []


def test_an_old_risk_is_migrated_without_losing_any_value():
    from app.domain.work_plan import migrate_work_plan

    data = {"work_plan": {"risks": [
        {"description": "new", "risk": "old", "severity": "high", "impact": "low"},
        {"risk": "x", "work_package": "All work packages", "mitigation": "m"},
    ], "effort": {"WP1": {"1": "²", "2": "4.5"}}}}  # fmt: skip
    assert migrate_work_plan(data, [])
    assert data["work_plan"]["risks"] == [
        {"description": "new", "likelihood": "", "severity": "high", "wps": [], "mitigation": ""},
        {"description": "x", "likelihood": "", "severity": "", "wps": [], "mitigation": "m"},
    ]
    assert data["work_plan"]["effort"] == {"WP1": {"2": 4.5}}
    assert data["work_plan_set_aside"] == [
        {"where": "risks › 0 › risk", "value": "old"},
        {"where": "risks › 0 › impact", "value": "low"},
        {"where": "risks › 1 › work_package", "value": "All work packages"},
        {"where": "effort › WP1 › 1", "value": "²"},
    ]


def test_without_personnel_costs_the_purchase_table_is_not_flagged_yet():
    purchases = plan(purchases=[{"partner": 10, "category": "travel", "cost": 500}])
    assert purchase_findings([(10, "Partner 1 (Belgium)")], {}, purchases) == []
