"""Validated agent data (ticket 04): every editable agent-data key has a schema, malformed
edits are refused with a clear message and nothing is saved, and the planner reports old
malformed rows instead of crashing. Tested through the API."""

import pytest
import pytest_asyncio

from app.db import repositories as repo
from app.domain.agent_data import read_agent_data
from tests.conftest import signed_in_client


@pytest_asyncio.fixture
async def client(clean_db):
    async with signed_in_client() as c:
        yield c


async def new_workspace(client) -> str:
    return (await client.post("/api/workspaces")).json()["id"]


IDEA = {
    "title": "Grid twin",
    "summary": "s",
    "builds_on": "",
    "beyond": "",
    "excellence": "",
    "publications": [],
    "citations": [],
}
IMPACT = {
    "outcomes": [{"outcome": "EO1", "result": "R1", "how": "h"}, {}],  # a just-added empty row
    "lead_users": [{"group": "Grid operators", "use": "u", "involvement": "i"}],
    "pathway": [
        {"stage": "outcome", "description": "d", "kpi": "k", "target": "5", "year": "2029"}
    ],
    "dec": [],
}
WORK_PLAN = {
    "descriptions": {"WP1": {"objectives": "o", "tasks": "T1.1", "partner_roles": "P1 leads"}},
    "deliverables": [
        {
            "number": "D1.1",
            "name": "t",
            "wp": "WP1",
            "lead": 1,
            "type": "R",
            "dissemination": "PU",
            "due_month": 3,
        },
        {},  # a just-added empty row
    ],  # fmt: skip
    "milestones": [
        {"number": "MS1", "name": "m", "wps": ["WP1"], "due_month": 6, "verification": "v"}
    ],
    "effort": {"WP1": {"1": 12, "2": 4.5}},
    "risks": [
        {
            "description": "r",
            "likelihood": "low",
            "severity": "high",
            "wps": ["WP1", "WP2"],
            "mitigation": "m",
        },
        {},
    ],  # fmt: skip
    "subcontracting": [{"partner": 2, "task": "Audit", "cost": 5000, "justification": "j"}, {}],
    "purchases": [
        {"partner": 1, "category": "equipment", "cost": 12500.5, "justification": "Servers"},
        {"partner": 1, "category": "travel", "cost": 0, "justification": ""},
    ],
    "capacity": "Partner 1 brings the data; Partner 2 the pilots.",
    "governance": "A steering board.",
}
VALID = {
    "ideas": [IDEA],
    "focus_idea": 0,
    "kq_answers": {"why": "Because."},
    "impact_plan": IMPACT,
    "work_plan": WORK_PLAN,
}


async def test_valid_edits_of_every_key_are_saved_unchanged(client):
    ws = await new_workspace(client)
    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json=VALID)

    assert r.status_code == 200
    saved = (await repo.get_workspace(ws)).agent_data
    assert {k: saved[k] for k in VALID} == VALID


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("ideas", {"title": "not a list"}),
        ("ideas", [{"summary": "no title"}]),
        ("focus_idea", "first"),
        ("focus_idea", -1),
        ("kq_answers", {"why": ["a", "list"]}),
        ("impact_plan", {"outcomes": "EO1 -> R1"}),
        ("impact_plan", {"pathway": [{"target": 5}]}),
        ("work_plan", {"deliverables": [{"due_month": "soon"}]}),
        ("work_plan", {"deliverables": [{"due_month": "3"}]}),  # months are numbers (C3)
        ("work_plan", {"milestones": [{"due_month": 500}]}),
        ("work_plan", {"effort": {"WP1": {"1": "lots"}}}),
        ("work_plan", {"details": {"WP1": {}}}),  # the old shape is migrated on load only
        ("work_plan", {"risks": [{"description": "r", "colour": "red"}]}),
        ("work_plan", {"risks": [{"risk": "r"}]}),  # the old shape is migrated on load only
        ("work_plan", {"effort": {"WP1": {"1": "6"}}}),  # person-months are numbers
        ("work_plan", {"subcontracting": [{"cost": -5}]}),
        ("work_plan", {"subcontracting": [{"cost": "5000"}]}),
        ("work_plan", {"purchases": [{"category": "car"}]}),
        ("work_plan", {"capacity": ["a list"]}),
    ],
)
async def test_a_wrong_shape_is_refused_and_nothing_is_saved(client, key, value):
    ws = await new_workspace(client)
    # the valid key comes first: a refused edit must not save half of the patch
    r = await client.patch(f"/api/workspaces/{ws}/agent-data",
                           json={"kq_answers": {"now": "kept?"}, key: value})  # fmt: skip

    assert r.status_code == 422
    body = r.json()
    assert body["error"] == "user_input_error" and body["field"] == key
    assert body["message"].startswith("This edit could not be saved:")
    assert (await repo.get_workspace(ws)).agent_data == {}


async def test_old_malformed_rows_still_load_the_planner_with_a_finding(client):
    ws_id = await new_workspace(client)
    ws = await repo.get_workspace(ws_id)
    ws.agent_data["work_plan"] = {
        "details": {"WP1": {"deliverables": [{"title": "no month", "month": None}],
                            "effort": {"1": "lots"}}},
        "risks": "not a table",
    }  # fmt: skip
    ws.agent_data["impact_plan"] = {"outcomes": [{"result": None}], "pathway": [7]}
    ws.wps = ws.wps[:3]  # no dissemination work package
    await repo.save_workspace(ws)

    r = await client.get(f"/api/workspaces/{ws_id}/planner")

    assert r.status_code == 200
    out = r.json()
    assert any(t.startswith("Some saved Management and Implementation rows") for t in out["tips"])
    assert any(t.startswith("Some saved Impact rows were repaired") for t in out["impact_tips"])
    wp_check = (
        "Your impact plan needs a dissemination, exploitation and communication work package."
    )
    assert wp_check in out["impact_tips"]  # checks that do not need the bad rows still run


async def test_valid_workspaces_get_the_same_planner_checks(client):
    ws = await new_workspace(client)
    await client.patch(f"/api/workspaces/{ws}/agent-data", json=VALID)

    out = (await client.get(f"/api/workspaces/{ws}/planner")).json()

    assert not any("could not be read" in t for t in out["tips"] + out["impact_tips"])
    assert "WP2 has no deliverable yet. Every work package needs at least one." in out["tips"]


def test_reading_returns_the_model_or_the_problem():
    model, problem = read_agent_data("work_plan", WORK_PLAN)
    assert problem == "" and model.effort["WP1"] == {"1": 12, "2": 4.5}

    model, problem = read_agent_data("work_plan", {"risks": "x"})
    assert model is None and "Critical risks (3.1e)" in problem

    # a refused table edit names its table, row and column (C8)
    model, problem = read_agent_data("work_plan", {"deliverables": [{}, {"due_month": 500}]})
    assert problem.startswith("Deliverables (3.1c), row 2, column due month:")

    model, problem = read_agent_data("work_plan", {"purchases": [{}, {}, {"cost": -1}]})
    assert problem.startswith("Purchase costs (3.1h), row 3, column cost:")
    model, problem = read_agent_data("work_plan", {"subcontracting": [{"task": 1}]})
    assert problem.startswith("Subcontracting (3.1g), row 1, column task:")
    model, problem = read_agent_data("work_plan", {"capacity": 3})
    assert problem.startswith("Consortium capacity (3.2):")

    model, problem = read_agent_data("impact_plan", None)
    assert model is None and problem == ""


@pytest.mark.parametrize(
    ("stored", "produced"),
    [
        ("StoredIdea", "Idea"),
        ("OutcomeRow", "OutcomeLink"),
        ("LeadUserRow", "LeadUser"),
        ("PathwayRow", "PathwayStep"),
        ("DecRow", "DecMeasure"),
        ("StoredImpactPlan", "ImpactPlan"),
        # RiskRow differs from the agent's Risk until ticket 13 (C38): it is migrated on save
    ],
)
def test_stored_rows_accept_every_field_the_agents_write(stored, produced):
    """Unknown columns are refused, so an agent schema field missing here would make the
    agent's own results unreadable."""
    from app.agents import schemas
    from app.domain import agent_data

    stored_fields = set(getattr(agent_data, stored).model_fields)
    assert set(getattr(schemas, produced).model_fields) == stored_fields


def test_the_agents_work_plan_is_saved_in_the_section_3_tables():
    """The agent still writes per work package (until ticket 13); it is stored as the tables."""
    from app.agents.actions import apply_work_plan
    from app.agents.schemas import WorkPlan
    from app.domain.workspace import Workspace

    ws = Workspace(id="w")
    plan = WorkPlan.model_validate(
        {"work_packages": [{"name": "WP1 Management", "start": 1, "end": 36, "lead_partner": 2,
           "objectives": ["Run the project", "Report"],
           "deliverables": [{"code": "D1.1", "title": "Plan", "month": 6, "type": "Report"}],
           "milestones": [{"code": "MS1", "title": "Kick-off", "month": 1, "verification": "v"}],
           "effort": {"1": 6, "2": 12}}],
         "risks": [{"risk": "Delay", "likelihood": "low", "impact": "high",
                    "work_package": "WP1, wp 3", "mitigation": "Back-up"}],
         "governance": "g"}
    )  # fmt: skip
    apply_work_plan(ws, plan.model_dump())

    saved = ws.agent_data["work_plan"]
    assert read_agent_data("work_plan", saved)[1] == ""
    lead = ws.partners[1].id
    assert saved["descriptions"]["WP1"]["objectives"] == "Run the project\nReport"
    assert saved["deliverables"] == [
        {"number": "D1.1", "name": "Plan", "wp": "WP1", "lead": lead, "type": "Report",
         "dissemination": "", "due_month": 6}
    ]  # fmt: skip
    assert saved["milestones"][0]["wps"] == ["WP1"]
    assert saved["risks"] == [
        {"description": "Delay", "likelihood": "low", "severity": "high", "wps": ["WP1", "WP3"],
         "mitigation": "Back-up"}
    ]  # fmt: skip
    assert "work_plan_repaired" not in ws.agent_data


def test_negative_effort_from_the_agent_is_saved_as_zero():
    from app.agents.actions import apply_work_plan
    from app.domain.workspace import Workspace

    ws = Workspace(id="w")
    wp = {"name": "Management", "start": 1, "end": 6, "lead_partner": 1, "effort": {"1": -3}}
    apply_work_plan(ws, {"work_packages": [wp], "risks": [], "governance": ""})

    assert ws.agent_data["work_plan"]["effort"]["WP1"] == {"1": 0.0}
    assert read_agent_data("work_plan", ws.agent_data["work_plan"])[1] == ""


async def test_focus_idea_must_point_at_an_existing_idea(client):
    ws = await new_workspace(client)
    await client.patch(f"/api/workspaces/{ws}/agent-data", json={"ideas": [IDEA]})

    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"focus_idea": 1})

    assert r.status_code == 422 and r.json()["field"] == "focus_idea"
    assert r.json()["message"] == (
        "This edit could not be saved: the chosen idea is not in the list of ideas."
    )
    assert "focus_idea" not in (await repo.get_workspace(ws)).agent_data
    # ideas and focus sent together are checked against each other
    r = await client.patch(f"/api/workspaces/{ws}/agent-data",
                           json={"ideas": [IDEA, IDEA], "focus_idea": 1})  # fmt: skip
    assert r.status_code == 200


async def test_focus_idea_without_any_idea_is_refused(client):
    ws = await new_workspace(client)
    r = await client.patch(f"/api/workspaces/{ws}/agent-data", json={"focus_idea": 0})
    assert r.status_code == 422 and r.json()["field"] == "focus_idea"


async def test_an_old_broken_impact_table_is_repaired_on_load_and_can_be_saved_again(client):
    ws_id = await new_workspace(client)
    ws = await repo.get_workspace(ws_id)
    ws.agent_data["impact_plan"] = {
        "outcomes": [{"outcome": "EO1", "result": None, "colour": "red"}, "a stray note"],
        "pathway": [{"kpi": "Pilots", "target": 5, "year": 2029}],
        "lead_users": [],
        "dec": [],
    }
    await repo.save_workspace(ws)

    out = (await client.get(f"/api/workspaces/{ws_id}/planner")).json()

    note = (
        "Some saved Impact rows were repaired when this Workspace opened: "
        "3 empty or number values became text and 2 items the table cannot show were set aside. "
        "Check the Impact table."
    )
    assert note in out["impact_tips"]
    assert not any("could not be read" in t for t in out["impact_tips"])
    saved = (await repo.get_workspace(ws_id)).agent_data
    assert saved["impact_plan"]["outcomes"] == [{"outcome": "EO1", "result": ""}]
    assert saved["impact_plan"]["pathway"] == [{"kpi": "Pilots", "target": "5", "year": "2029"}]
    assert saved["impact_plan_set_aside"] == [
        {"where": "outcomes › 0 › colour", "value": "red"},
        {"where": "outcomes › 1", "value": "a stray note"},
    ]

    # the page sends the whole repaired table back with one cell edited: it saves
    table = saved["impact_plan"]
    table["outcomes"][0]["result"] = "R1"
    r = await client.patch(f"/api/workspaces/{ws_id}/agent-data", json={"impact_plan": table})
    assert r.status_code == 200
    out = (await client.get(f"/api/workspaces/{ws_id}/planner")).json()
    assert note not in out["impact_tips"]  # the note goes once the user has saved the table


async def test_a_valid_impact_table_is_not_touched_on_load(client):
    ws = await new_workspace(client)
    await client.patch(f"/api/workspaces/{ws}/agent-data", json={"impact_plan": IMPACT})

    out = (await client.get(f"/api/workspaces/{ws}/planner")).json()

    assert not any("repaired" in t for t in out["impact_tips"])
    saved = (await repo.get_workspace(ws)).agent_data
    assert saved["impact_plan"] == IMPACT and "impact_plan_set_aside" not in saved


def test_the_frontend_names_the_section_3_tables_as_the_backend_does():
    """One list of table names (C40): the refused-edit messages and the page headings agree."""
    import json
    from pathlib import Path

    from app.domain.agent_data import TABLES

    shared = Path(__file__).parents[2] / "frontend/src/lib/section3-tables.json"
    assert json.loads(shared.read_text(encoding="utf-8")) == TABLES


def test_drafting_again_keeps_the_tables_the_agent_does_not_draft():
    from app.agents.actions import apply_work_plan
    from app.domain.workspace import Workspace

    ws = Workspace(id="w")
    ws.agent_data["work_plan"] = {**WORK_PLAN}
    apply_work_plan(ws, {"work_packages": [], "risks": [], "governance": "new"})

    saved = ws.agent_data["work_plan"]
    # rows come back with every column (an empty row gets its defaults)
    assert saved["subcontracting"][0] == WORK_PLAN["subcontracting"][0]
    assert len(saved["subcontracting"]) == 2
    assert saved["purchases"] == WORK_PLAN["purchases"]
    assert saved["capacity"] == WORK_PLAN["capacity"] and saved["governance"] == "new"
