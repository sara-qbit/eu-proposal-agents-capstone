"""v1.5: call brief, read_call_section, Project list, self-check node, idea assessment."""

import json

import httpx
import pytest_asyncio
from langchain_core.messages import AIMessage, HumanMessage

from app.agents import actions, call_brief, preview
from app.agents import project_list as plist
from app.agents.call_rules import Target
from app.agents.context import AgentContext, set_ctx
from app.agents.schemas import CallBrief, Idea, Ideas, Regulation, SelfCheck
from app.api.main import app
from app.domain.calls import Call
from app.domain.rules_table import GENERAL
from app.domain.workspace import FundedProject, Workspace
from app.graphs import runtime
from app.graphs.react import build_agent_graph
from app.llm import Usage
from app.tools import agent_tools

CALL = Call(
    id="HORIZON-HLTH-TEST-01",
    programme="HORIZON",
    action_type="RIA",
    title="Trustworthy AI for clinical decision support",
    expected_outcome=(
        "Project results are expected to contribute to all of the following outcomes:\n"
        "• Clinicians use validated AI decision support in daily care across Europe.\n"
        "• Health systems reduce diagnostic delays with trustworthy AI tools.\n"
    ),
    scope=(
        "Proposals should develop explainable AI models validated in at least three hospitals.\n"
        "Proposals should build on the European Health Data Space pilots and comply "
        "with the AI Act.\n"
    ),
    conditions="Described in Annex B of the General Annexes.",
)


def make_ctx(thread: str, call: Call | None = CALL) -> AgentContext:
    target = Target(id=call.id if call else "gen-RIA", title=call.title if call else "General",
                    meta="RIA", rules=GENERAL["gen-RIA"]["rules"], call=call)  # fmt: skip
    ctx = AgentContext(
        workspace_id="w15", target=target, context_text="Call: test", query_text="ai"
    )
    set_ctx(thread, ctx)
    return ctx


# --- call brief -----------------------------------------------------------------------------


def test_heuristic_brief_lists_outcomes_scope_and_regulations():
    brief = call_brief.heuristic_brief(CALL)
    assert (
        len(brief.expected_outcomes) == 2
    )  # the "Project results are expected…" lead-in is dropped
    assert any("three hospitals" in s for s in brief.scope_items)
    names = {r.name for r in brief.regulations}
    assert "AI Act" in names and "European Health Data Space (EHDS)" in names
    assert any("Health Data Space" in x.name for x in brief.linked_items)


def test_brief_text_numbers_items():
    text = call_brief.brief_text(call_brief.heuristic_brief(CALL))
    assert "EO1:" in text and "EO2:" in text and "S1:" in text and "AI Act" in text


async def test_brief_is_cached_and_never_misses_a_named_regulation(clean_db, llm_on, monkeypatch):
    calls = []

    async def fake(schema, system, user, model_key=None):
        calls.append(1)
        return CallBrief(expected_outcomes=["EO a"], scope_items=["S a"], required_activities=[],
                         linked_items=[], regulations=[Regulation(name="GDPR", why="data")],
                         cross_cutting=[]), Usage(input_tokens=5)  # fmt: skip

    monkeypatch.setattr(call_brief, "structured_call", fake)
    brief, _ = await call_brief.get_call_brief(CALL, None)
    names = {r.name for r in brief.regulations}
    assert {"GDPR", "AI Act"} <= names  # the LLM missed the AI Act; the text check adds it
    again, usage = await call_brief.get_call_brief(CALL, None)
    assert len(calls) == 1 and usage.input_tokens == 0 and again == brief


# --- tools ----------------------------------------------------------------------------------


async def test_read_call_section_tool(clean_db):
    make_ctx("t-read")
    cfg = {"configurable": {"thread_id": "t-read"}}
    out = await agent_tools.read_call_section.ainvoke({"section": "scope"}, config=cfg)
    assert "three hospitals" in out and out.startswith("<data")
    make_ctx("t-read-none", call=None)
    out = await agent_tools.read_call_section.ainvoke(
        {"section": "scope"}, config={"configurable": {"thread_id": "t-read-none"}}
    )
    assert "No specific call" in out


async def test_project_list_tool_and_reindex(clean_db):
    from app.db.database import get_pool, resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    make_ctx("t-plist")
    out = await agent_tools.add_to_project_list.ainvoke(
        {"name": "AI Act", "kind": "regulation", "note": "high-risk medical AI"},
        config={"configurable": {"thread_id": "t-plist"}},
    )
    assert "AI Act" in out
    items = await plist.list_items("w15", CALL.id)
    assert [(i.name, i.kind, i.added_by) for i in items] == [("AI Act", "regulation", "agent")]
    assert await plist.list_items("w15", "OTHER-CALL") == []  # per call

    ws = Workspace(
        id="w15",
        target=CALL.id,
        pubs="Sepsis prediction with deep learning (2024)",
        projects=[FundedProject(id=1, name="MedXAI", results="sepsis model")],
    )
    await plist.reindex(ws)
    await plist.reindex(ws)  # replacing, not duplicating
    async with get_pool().connection() as conn:
        rows = await (await conn.execute(
            "SELECT source, count(*) FROM documents WHERE workspace_id = 'w15' GROUP BY source"
        )).fetchall()  # fmt: skip
    assert dict(rows) == {"funded_project": 1, "publication": 1, "project_list": 1}


# --- self-check node ------------------------------------------------------------------------


class AnswerModel:
    """Answers without tools; structured output returns one idea titled by the round."""

    def __init__(self):
        self.rounds = 0
        self.seen: list[str] = []

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages, config=None):
        self.seen.append(messages[-1].content if isinstance(messages[-1].content, str) else "")
        return AIMessage("ok")

    def with_structured_output(self, schema, **kw):
        outer = self

        class S:
            async def ainvoke(self, messages, config=None):
                outer.rounds += 1
                idea = Idea(title=f"round {outer.rounds}", summary="s", builds_on="", beyond="",
                            excellence="", publications=[], citations=[])  # fmt: skip
                return {"parsed": Ideas(ideas=[idea]), "raw": AIMessage("")}

        return S()


async def test_self_check_sends_the_agent_back_once(db, monkeypatch):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    model = AnswerModel()
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)
    verdicts = [SelfCheck(ok=False, issues=["Idea ignores EO2"])]

    async def fake_check(schema, system, user, model_key=None):
        return verdicts.pop(0), Usage(input_tokens=3)

    monkeypatch.setattr("app.graphs.react.structured_call", fake_check)
    graph = build_agent_graph("t", "You test.", [], Ideas, check=True)
    make_ctx("t-check")
    out = await graph.ainvoke(
        {"messages": [HumanMessage("go")], "tool_calls": 0, "result": None},
        {"configurable": {"thread_id": "t-check"}},
    )
    assert out["result"]["ideas"][0]["title"] == "round 2"  # rewritten after the self-check
    assert out["checks"] == 2 and verdicts == []  # one check, then the retry is accepted
    assert any("Idea ignores EO2" in s for s in model.seen)


# --- idea assessment ------------------------------------------------------------------------


def test_assess_idea_task_and_result():
    ws = Workspace(id="w1", target=CALL.id)
    ctx = make_ctx("t-assess")
    text = actions.task_message("assess_idea", ws, ctx, {"message": "AI triage for sepsis"})
    assert "AI triage for sepsis" in text and "EO1" in text
    result = preview.assess_idea(ws, ctx.target, "AI triage for sepsis. More text.")
    actions.apply_result(ws, "assess_idea", result, {})
    assert ws.agent_data["idea_assessment"]["improved_idea"]["title"] == "AI triage for sepsis"
    assert set(ws.agent_data["kq_answers"]) == {"why", "eu", "avail", "now", "you"}
    assert len(result["outcome_coverage"]) == 2
    assert {r["name"] for r in result["regulations"]} >= {"AI Act"}


@pytest_asyncio.fixture
async def client(clean_db):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_project_list_api_is_per_call(client):
    ws = (await client.post("/api/workspaces")).json()
    base = f"/api/workspaces/{ws['id']}/project-list"
    items = (
        await client.post(base, json={"kind": "regulation", "name": "GDPR", "note": "data"})
    ).json()  # noqa: E501
    assert [i["name"] for i in items] == ["GDPR"] and items[0]["added_by"] == "user"
    await client.patch(f"/api/workspaces/{ws['id']}", json={"target": "gen-IA"})
    assert (await client.get(base)).json() == []
    await client.patch(f"/api/workspaces/{ws['id']}", json={"target": "gen-RIA"})
    items = (await client.get(base)).json()
    assert (await client.delete(f"{base}/{items[0]['id']}")).json() == []


async def test_assess_idea_action_in_preview_mode(client):
    ws = (await client.post("/api/workspaces")).json()
    events = []
    async with client.stream(
        "POST", f"/api/workspaces/{ws['id']}/actions/assess_idea", json={"message": "AI for sepsis"}
    ) as r:
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(json.loads(line[5:]))
    assert any(e["type"] == "result" for e in events)
    data = (await client.get(f"/api/workspaces/{ws['id']}/agent-data")).json()
    assert data["idea_assessment"]["restated"] == "AI for sepsis"


def test_empty_ideas_or_impact_is_an_error():
    import pytest

    from app.errors import LLMOutputError

    ws = Workspace(id="w1")
    with pytest.raises(LLMOutputError):
        actions.apply_result(ws, "ideas", {"ideas": []}, {})
    with pytest.raises(LLMOutputError):
        actions.apply_result(ws, "impact", {"outcomes": []}, {})
