from app.agents.actions import apply_work_plan
from app.agents.planner import impact_checks, plan, work_plan_detail_checks
from app.domain.workspace import Workspace


def _wp(title, start, end, lead):
    return {"title": title, "lead_partner": lead, "start": start, "end": end,
            "objectives": "o", "tasks": "t", "partner_roles": "r"}  # fmt: skip


WORK_PLAN = {
    "work_packages": [_wp("Management", 1, 40, 1), _wp("Pilots", 6, 30, 3)],
    "deliverables": [
        {
            "number": "D1.1",
            "name": "Plan",
            "wp": "WP1",
            "lead": 1,
            "type": "R",
            "dissemination": "PU",
            "due_month": 3,
        }
    ],  # fmt: skip
    "milestones": [
        {
            "number": "MS1",
            "name": "Kick-off",
            "wps": ["WP1"],
            "due_month": 1,
            "verification": "Minutes",
        }
    ],  # fmt: skip
    "risks": [
        {
            "description": "Delay",
            "likelihood": "medium",
            "severity": "high",
            "wps": ["WP2"],
            "mitigation": "Backup site",
        }
    ],  # fmt: skip
    "effort": [
        {"wp": "WP1", "partner": 1, "person_months": 10},
        {"wp": "WP1", "partner": 2, "person_months": 2},
        {"wp": "WP2", "partner": 2, "person_months": 20},
        {"wp": "WP2", "partner": 2, "person_months": -4},
    ],  # fmt: skip
    "subcontracting": [],
    "purchases": [],
    "capacity": "",
    "governance": "Steering committee.",
}


def test_apply_work_plan_maps_partner_numbers_and_clamps_months():
    ws = Workspace(duration=36)
    apply_work_plan(ws, WORK_PLAN)
    assert [(w.name, w.start, w.end, w.lead) for w in ws.wps] == [
        ("Management", 1, 36, 1),
        ("Pilots", 6, 30, 3),
    ]
    assert ws.agent_data["work_plan"]["deliverables"][0]["number"] == "D1.1"
    assert ws.agent_data["work_plan"]["risks"][0]["mitigation"] == "Backup site"


def test_work_plan_detail_checks():
    ws = Workspace(duration=36)
    apply_work_plan(ws, WORK_PLAN)
    tips = work_plan_detail_checks(ws, personnel_eur=1_500_000)
    assert "WP2 has no deliverable yet. Every work package needs at least one." in tips
    assert "The leader of WP2 has no person-months in it." in tips
    assert any(t.startswith("Partner 3 (Norway) has no effort") for t in tips)
    assert any(t.startswith("Check the effort against the budget") for t in tips)  # €46,875/PM
    assert work_plan_detail_checks(Workspace(), 1) == []  # no work plan yet: no checks


def test_impact_checks():
    ws = Workspace()
    ws.agent_data["impact_plan"] = {
        "outcomes": [{"outcome": "Better grids", "result": "", "how": ""}],
        "pathway": [
            {"stage": "impact", "description": "x", "kpi": "CO2", "target": "lower", "year": "2030"}
        ],  # noqa: E501
    }
    tips = impact_checks(ws)
    assert "Link every Expected Outcome of the call to at least one project result." in tips
    assert "Give every KPI in the pathway to impact a target number." in tips
    out = plan(ws, None)
    assert out.impact_tips == tips


def test_negative_effort_from_the_agent_counts_as_zero():
    ws = Workspace(duration=36)
    apply_work_plan(ws, WORK_PLAN)
    assert ws.agent_data["work_plan"]["effort"] == {
        "WP1": {"1": 10.0, "2": 2.0},
        "WP2": {"2": 20.0},
    }
