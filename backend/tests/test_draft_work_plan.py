"""The "Draft work plan" Action (ticket 13): the Project Manager agent fills every Part B
section 3 table in one structured output; the user edits the result; B3 Implementation and the
Evaluator read the tables."""

import json

import pytest
import pytest_asyncio
from langchain_core.messages import AIMessage

from app.agents import schemas
from app.domain import agent_data
from app.graphs import runtime
from tests.conftest import load_fixture, signed_in_client

# --- the agent writes the tables' own rows (C38) ------------------------------------------


@pytest.mark.parametrize(
    ("stored", "produced"),
    [
        ("DeliverableRow", "DeliverableDraft"),
        ("MilestoneRow", "MilestoneDraft"),
        ("RiskRow", "RiskDraft"),
        ("SubcontractRow", "SubcontractDraft"),
        ("PurchaseRow", "PurchaseDraft"),
    ],
)
def test_the_agent_writes_the_same_columns_as_the_section_3_tables(stored, produced):
    assert set(getattr(schemas, produced).model_fields) == set(
        getattr(agent_data, stored).model_fields
    )


def test_the_agent_describes_each_work_package_with_the_columns_of_table_3_1b():
    assert set(agent_data.WpDescription.model_fields) <= set(schemas.WorkPackageDraft.model_fields)


def test_the_agent_drafts_every_section_3_table():
    drafted = set(schemas.WorkPlan.model_fields) - {"work_packages"}
    assert set(agent_data.TABLES) - {"descriptions"} <= drafted


def test_the_agent_uses_the_forms_codes():
    from typing import get_args

    fields = schemas.DeliverableDraft.model_fields
    assert set(get_args(fields["type"].annotation)) == set(agent_data.DELIVERABLE_TYPES)
    assert set(get_args(fields["dissemination"].annotation)) == set(agent_data.DISSEMINATION)
    category = schemas.PurchaseDraft.model_fields["category"].annotation
    assert set(get_args(category)) == {"travel", "equipment", "goods"}


# --- the Action through the API, with a recorded answer ------------------------------------

RECORDED = load_fixture("pm_work_plan.json")
PARTNERS = [
    {"id": 11, "name": "Grid Lab", "country": "Germany", "status": "MS", "type": "HE", "gep": True},
    {"id": 12, "name": "", "country": "Spain", "status": "MS", "type": "SME", "gep": False},
    {"id": 13, "name": "", "country": "Norway", "status": "AC", "type": "RES", "gep": True},
]
COSTS = {"11": {"personnel": 600000, "other": 0, "sub": 0},
         "12": {"personnel": 400000, "other": 0, "sub": 0},
         "13": {"personnel": 500000, "other": 0, "sub": 0}}  # fmt: skip


class RecordedPM:
    """Fake chat model: answers without tools, then gives `answer` as its structured output
    (`None`: an answer that does not fit the schema, every time)."""

    def __init__(self, answer: dict | None):
        self.answer = answer
        self.finals = 0

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages, config=None):
        return AIMessage("I have drafted the work plan.")

    def with_structured_output(self, schema, **kwargs):
        outer = self

        class Structured:
            async def ainvoke(self, messages, config=None):
                outer.finals += 1
                if outer.answer is None:
                    return {"raw": AIMessage("{}"), "parsed": None, "parsing_error": "no JSON"}
                return {"raw": AIMessage(""), "parsed": schema.model_validate(outer.answer)}

        return Structured()


@pytest_asyncio.fixture
async def client(clean_db, llm_on):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    async with signed_in_client() as c:
        yield c


@pytest.fixture
def pm(monkeypatch):
    def use(answer):
        model = RecordedPM(answer)
        monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)
        return model

    return use


async def run(client, ws_id: str, action: str, **body) -> list[dict]:
    events = []
    async with client.stream("POST", f"/api/workspaces/{ws_id}/actions/{action}", json=body) as r:
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    return events


async def consortium(client) -> str:
    ws = (await client.post("/api/workspaces")).json()["id"]
    r = await client.patch(f"/api/workspaces/{ws}", json={"partners": PARTNERS, "costs": COSTS})
    assert r.status_code == 200, r.text
    return ws


async def test_the_action_fills_every_section_3_table_and_the_planner_checks_it(client, pm):
    pm(RECORDED)
    ws = await consortium(client)

    events = await run(client, ws, "work_plan")

    assert events[-1]["type"] == "result", events
    saved = (await client.get(f"/api/workspaces/{ws}")).json()
    assert [(w["name"], w["start"], w["end"], w["lead"]) for w in saved["wps"]] == [
        ("Project management", 1, 36, 11),
        ("Grid twin research and design", 1, 18, 13),
        ("Development and pilots", 12, 36, 12),  # M40 is cut to the 36 months
        ("Dissemination, exploitation and communication", 1, 36, 11),
    ]
    plan = saved["agent_data"]["work_plan"]
    assert plan["descriptions"]["WP2"] == {
        "objectives": "Design the digital twin of the distribution grid.",
        "tasks": "T2.1 Requirements (M1-M6)\nT2.2 Twin architecture (M4-M18)",
        "partner_roles": "Partner 3 leads the research; Partner 2 brings the utility's needs.",
    }
    assert plan["deliverables"][2] == {"number": "D2.1", "name": "Twin architecture",
        "wp": "WP2", "lead": 13, "type": "R", "dissemination": "PU", "due_month": 18}  # fmt: skip
    assert plan["milestones"][1]["wps"] == ["WP3", "WP4"]
    assert plan["risks"][0]["severity"] == "high" and plan["risks"][1]["wps"] == ["WP2", "WP3"]
    assert plan["effort"]["WP2"] == {"3": 30.0, "2": 6.0}  # by partner number, as table 3.1f
    assert plan["subcontracting"] == [{"partner": 12, "task": "Certification audit of the "
        "pilot software", "cost": 40000.0, "justification": "An accredited body must certify "
        "the software; no partner may do it."}]  # fmt: skip
    assert [(p["partner"], p["category"], p["cost"]) for p in plan["purchases"]] == [
        (12, "equipment", 70000.0), (11, "travel", 30000.0)]  # fmt: skip
    assert plan["capacity"].startswith("Partner 1 brings grid research")
    assert plan["governance"].startswith("Partner 1 coordinates.")

    tips = (await client.get(f"/api/workspaces/{ws}/planner")).json()["tips"]
    assert any(t.startswith("Table 3.1h is required for Partner 2 (Spain)") for t in tips), tips
    assert not any("has no deliverable" in t or "no mitigation" in t for t in tips), tips


@pytest.mark.parametrize(
    "answer",
    [None, {**RECORDED, "work_packages": []}],  # no JSON at all; a plan without work packages
)
async def test_an_invalid_answer_is_shown_as_an_incomplete_answer_and_nothing_is_saved(
    client, pm, answer
):
    pm(answer)
    ws = await consortium(client)
    before = (await client.get(f"/api/workspaces/{ws}")).json()

    events = await run(client, ws, "work_plan")

    incomplete = "The agent's answer was incomplete, please try again."
    assert events[-1] == {"type": "error", "code": "llm_output_error", "message": incomplete}
    after = (await client.get(f"/api/workspaces/{ws}")).json()
    assert after["wps"] == before["wps"] and "work_plan" not in after["agent_data"]


# --- B3 Implementation and the Evaluator read the section 3 tables -------------------------


async def test_b3_and_the_evaluator_are_given_the_section_3_tables(client, pm, monkeypatch):
    from app.agents import drafting
    from app.llm import Usage

    pm(RECORDED)
    ws = await consortium(client)
    await run(client, ws, "work_plan")
    seen: dict[str, str] = {}

    async def fake_structured_call(schema, system, user, model_key=None, **kwargs):
        if schema is drafting.Evaluation:
            seen["evaluator"] = system + user
            return schema(excellence=4, impact=4, implementation=4, outcomes=[], strengths=[],
                          weaknesses=[], summary="Good."), Usage()  # fmt: skip
        if "`b3`" in user:
            seen["b3"] = user
        return schema(parts=[]), Usage()

    async def no_hits(*args, **kwargs):
        return [], Usage()

    monkeypatch.setattr(drafting, "structured_call", fake_structured_call)
    monkeypatch.setattr(drafting, "search_knowledge", no_hits)

    events = await run(client, ws, "four")

    assert any(e["type"] == "interrupt" for e in events), events
    for who in ("b3", "evaluator"):
        text = seen[who]
        assert "Part B section 3" in text, who
        assert "WP2 Grid twin research and design (lead Partner 3 (Norway), M1-M18" in text, who
        assert "D2.1 Twin architecture (WP2, R, PU, M18)" in text, who
        assert "MS2 Pilots running (WP3, WP4, M30)" in text, who
        assert "A pilot site withdraws" in text, who


# --- overlapping Actions, call switches and deletes (C27, C36) -----------------------------


class InterferingPM(RecordedPM):
    """A recorded PM that lets `during` happen while it works (another user's change), and then
    remembers a fact (a Store write after it)."""

    def __init__(self, answer, during):
        super().__init__(answer)
        self.during = during
        self.turns = 0

    async def ainvoke(self, messages, config=None):
        self.turns += 1
        if self.turns == 1:
            await self.during()
            fact = {"fact": "Partner 2 runs pilots"}
            return AIMessage("", tool_calls=[{"name": "remember", "id": "r1", "args": fact}])
        return AIMessage("I have drafted the work plan.")


async def test_a_result_is_dropped_when_the_call_changed_while_the_agent_worked(
    client, monkeypatch
):
    ws = await consortium(client)
    before = (await client.get(f"/api/workspaces/{ws}")).json()

    async def switch_call():
        r = await client.patch(f"/api/workspaces/{ws}", json={"target": "gen-IA"})
        assert r.status_code == 200

    model = InterferingPM(RECORDED, switch_call)
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)

    events = await run(client, ws, "work_plan")

    assert events[-1] == {"type": "error", "code": "user_input_error", "message": (
        "The call changed while the agent worked, so its result was not saved. "
        "Run it again for the selected call.")}  # fmt: skip
    after = (await client.get(f"/api/workspaces/{ws}")).json()
    assert after["target"] == "gen-IA" and "work_plan" not in after["agent_data"]
    assert after["wps"] == before["wps"]
    # back on the first call, nothing of the dropped run appears either
    await client.patch(f"/api/workspaces/{ws}", json={"target": before["target"]})
    back = (await client.get(f"/api/workspaces/{ws}")).json()
    assert "work_plan" not in back["agent_data"] and back["wps"] == before["wps"]


async def test_an_action_running_while_its_workspace_is_deleted_leaves_nothing(
    client, clean_db, monkeypatch
):
    from tests.test_privacy import leftovers

    ws = await consortium(client)

    async def delete():
        assert (await client.delete(f"/api/workspaces/{ws}")).status_code == 200

    model = InterferingPM(RECORDED, delete)
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)

    events = await run(client, ws, "work_plan")

    assert events[-1]["type"] == "error", events
    assert await leftovers(clean_db, ws) == {"workspace": 0, "memberships": 0, "share_tokens": 0,
        "documents": 0, "usage": 0, "store": 0, "checkpoints": 0}  # fmt: skip


async def test_two_paused_runs_saved_at_once_are_both_kept(client):
    from app.db import repositories as repo

    ws = await consortium(client)
    a, b = await repo.get_workspace(ws), await repo.get_workspace(ws)
    a.agent_data.setdefault("pending", {})["ws:a"] = {"action": "ideas"}
    b.agent_data.setdefault("pending", {})["ws:b"] = {"action": "impact"}
    await repo.save_workspace(a)
    await repo.save_workspace(b)

    pending = (await repo.get_workspace(ws)).agent_data["pending"]
    assert pending == {"ws:a": {"action": "ideas"}, "ws:b": {"action": "impact"}}

    a = await repo.get_workspace(ws)
    del a.agent_data["pending"]["ws:a"]  # a run that ends removes only its own paused run
    b = await repo.get_workspace(ws)
    b.agent_data["pending"]["ws:c"] = {"action": "four"}
    await repo.save_workspace(a)
    await repo.save_workspace(b)
    assert set((await repo.get_workspace(ws)).agent_data["pending"]) == {"ws:b", "ws:c"}


async def test_a_paused_restricted_run_stays_restricted_when_resumed(client, monkeypatch):
    """C16: `restricted` is saved with the paused run, so its resume runs no tools."""
    from app.agents import actions
    from app.db import repositories as repo
    from tests.test_agent_context import ArxivModel, collect

    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: ArxivModel())
    real = actions.make_context

    async def arxiv_context(ws, model):
        return (await real(ws, model)).model_copy(update={"use_arxiv": True})

    async def not_cached(self, arxiv_id):
        return False

    async def allowed(text, model):
        from app.agents.guard import GuardCheck

        return GuardCheck(checked=True)

    monkeypatch.setattr(actions, "make_context", arxiv_context)
    monkeypatch.setattr(actions, "check_message", allowed)
    monkeypatch.setattr("app.tools.agent_tools.ArxivClient.is_cached", not_cached)
    ws = await repo.create_workspace()
    events = await collect(actions.run_action(ws, "chat_sea", None, {"message": "read it"}))
    thread = next(e for e in events if e["type"] == "interrupt")["thread_id"]
    ws = await repo.get_workspace(ws.id)
    assert ws.agent_data["pending"][thread]["restricted"] is False
    ws.agent_data["pending"][thread]["restricted"] = True  # as if the guard had been down
    await repo.save_workspace(ws)

    ws = await repo.get_workspace(ws.id)
    events = await collect(actions.resume_action(ws, thread, {"action": "skip"}))

    text = next(e for e in events if e["type"] == "message")["text"]
    assert text.startswith(actions.GUARD_DOWN_NOTE)
    assert "Rejected: 'fetch_arxiv_fulltext' is not one of your tools." in text


async def test_a_tool_that_answers_with_a_command_keeps_its_reply(client):
    """C16: `run_tools` maps replies back by call id; a tool answering with a Command carries
    its reply inside the Command and it still reaches the model (no KeyError, no lost reply)."""
    from typing import Annotated

    from langchain_core.messages import ToolMessage
    from langchain_core.tools import InjectedToolCallId, tool
    from langgraph.types import Command

    from app.agents.call_rules import Rules, Target
    from app.agents.context import AgentContext, agent_context
    from app.graphs.react import build_agent_graph

    @tool
    def command_tool(call_id: Annotated[str, InjectedToolCallId]) -> Command:
        """A tool that answers with a graph command."""
        return Command(update={"messages": [ToolMessage("from the command", tool_call_id=call_id)]})

    seen: list[str] = []

    class Model:
        def bind_tools(self, tools):
            return self

        async def ainvoke(self, messages, config=None):
            replies = [str(m.content) for m in messages if m.type == "tool"]
            if not replies:
                return AIMessage("", tool_calls=[{"name": "command_tool", "id": "c1", "args": {}}])
            seen.extend(replies)
            return AIMessage("done")

    import app.graphs.react as react

    real = react.get_chat_model
    react.get_chat_model = lambda *a, **k: Model()
    try:
        graph = build_agent_graph("command", "system", [command_tool], chat=True)
        target = Target(id="gen-RIA", title="t", meta="m", rules=Rules())
        ctx = AgentContext(workspace_id="w", context_text="", query_text="", target=target)
        with agent_context(ctx):
            await graph.ainvoke({"messages": [AIMessage("hi")], "tool_calls": 0},
                                {"configurable": {"thread_id": "w:command:1"}})  # fmt: skip
    finally:
        react.get_chat_model = real

    assert seen == ["from the command"]
