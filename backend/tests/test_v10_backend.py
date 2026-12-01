from app.agents.actions import apply_work_plan
from app.agents.planner import impact_checks, plan, work_plan_detail_checks
from app.domain.workspace import Workspace

WORK_PLAN = {
    "work_packages": [
        {
            "name": "Management",
            "start": 1,
            "end": 40,
            "lead_partner": 1,
            "objectives": ["Run the project"],
            "deliverables": [{"code": "D1.1", "title": "Plan", "month": 3, "type": "Report"}],
            "milestones": [
                {"code": "MS1", "title": "Kick-off", "month": 1, "verification": "Minutes"}
            ],  # noqa: E501
            "effort": {"1": 10, "2": 2},
        },
        {
            "name": "Pilots",
            "start": 6,
            "end": 30,
            "lead_partner": 3,
            "objectives": ["Test"],
            "deliverables": [],
            "milestones": [],
            "effort": {"2": 20},
        },
    ],
    "risks": [
        {
            "risk": "Delay",
            "likelihood": "medium",
            "impact": "high",
            "work_package": "WP2",
            "mitigation": "Backup site",
        }
    ],  # noqa: E501
    "governance": "Steering committee.",
}


def test_apply_work_plan_maps_partner_numbers_and_clamps_months():
    ws = Workspace(duration=36)
    apply_work_plan(ws, WORK_PLAN)
    assert [(w.name, w.start, w.end, w.lead) for w in ws.wps] == [
        ("Management", 1, 36, 1),
        ("Pilots", 6, 30, 3),
    ]
    assert ws.agent_data["work_plan"]["details"]["WP1"]["deliverables"][0]["code"] == "D1.1"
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
