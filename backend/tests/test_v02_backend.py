from datetime import date

import httpx
import respx
from langchain_core.messages import AIMessage, HumanMessage

from app.agents import actions
from app.agents.call_rules import Target
from app.agents.context import AgentContext, arxiv_gate, set_ctx
from app.agents.planner import plan, work_plan_tips
from app.agents.schemas import KeyAnswer, KeyAnswers
from app.clients.arxiv import parse_feed
from app.clients.openalex import OpenAlexClient, abstract_from_index, keywords
from app.domain.calls import Call
from app.domain.rules_table import EXAMPLE_CALLS, GENERAL
from app.domain.workspace import Workspace
from app.graphs import runtime
from app.graphs.react import build_agent_graph
from app.rag import DocIn, add_documents, chunk_text, search_knowledge
from app.tools import agent_tools

# --- Planner (rule-based) -----------------------------------------------------------------


def test_planner_tips_default_work_plan():
    tips = work_plan_tips(Workspace())
    assert tips == [
        "Link each work package to your objectives. The work plan is scored under Implementation."
    ]


def test_planner_tips_missing_management_and_lead():
    ws = Workspace()
    ws.wps = ws.wps[1:3]
    tips = work_plan_tips(ws)
    assert any("project management work package" in t for t in tips)
    assert any("dissemination, exploitation and communication" in t for t in tips)
    assert any(t.startswith("Partner 1 (Germany) doesn’t lead") for t in tips)


def test_planner_countdown_and_budget_for_ia_call():
    c2 = next(c for c in EXAMPLE_CALLS if c.id == "c2")
    ws = Workspace(target="c2")
    out = plan(ws, c2, today=date(2026, 11, 17))
    assert out.deadline_iso == "2027-02-22"
    assert out.steps[0]["when"] == "By 30 Nov 2026"
    assert out.days_left_label == "97 days left"
    sme = next(r for r in out.budget_rows if r["kind"].startswith("SME"))
    assert sme["rate"] == 70  # IA: for-profit 70%
    assert out.funding["rateHeadline"] == "70% · 100%"
    assert out.budget_ok  # well under €12M


def test_planner_closed_call_has_no_budget():
    c9 = next(c for c in EXAMPLE_CALLS if c.id == "c9")
    out = plan(Workspace(target="c9"), c9)
    assert out.budget_rows == [] and out.funding["closed"]
    assert out.deadline_note == "This call is closed."


# --- arXiv gate, clients ---------------------------------------------------------------------


def test_arxiv_gate():
    def call(**kw):
        return Call(id="x", title="t", **kw)

    assert arxiv_gate(call(programme="DIGITAL"))
    assert arxiv_gate(call(programme="HORIZON", cluster="5"))
    assert not arxiv_gate(call(programme="HORIZON", cluster="1"))
    assert arxiv_gate(call(programme="HORIZON", cluster="1"), "Computer Science")


def test_openalex_helpers():
    assert abstract_from_index({"grids": [1], "Smart": [0]}) == "Smart grids"
    assert keywords("Operational grid demonstrator for the AI of grids", 3) == (
        "Operational grid demonstrator"
    )


@respx.mock
async def test_find_organisations_ranks_by_evidence(clean_db):
    respx.get("https://api.openalex.org/awards").mock(
        return_value=httpx.Response(
            200,
            json={
                "group_by": [
                    {"key": "https://openalex.org/I1", "key_display_name": "Uni A", "count": 3}
                ]
            },  # noqa: E501
        )
    )
    respx.get("https://api.openalex.org/works").mock(
        return_value=httpx.Response(
            200,
            json={
                "group_by": [
                    {"key": "https://openalex.org/I2", "key_display_name": "Lab B", "count": 40},
                    {"key": "https://openalex.org/I3", "key_display_name": "US Lab", "count": 90},
                ]
            },
        )
    )
    respx.get("https://api.openalex.org/institutions").mock(
        return_value=httpx.Response(
            200,
            json={
                "results": [
                    {"id": "https://openalex.org/I1", "country_code": "DE", "type": "education"},
                    {"id": "https://openalex.org/I2", "country_code": "FR", "type": "facility"},
                    {"id": "https://openalex.org/I3", "country_code": "US", "type": "facility"},
                ]
            },
        )
    )
    orgs = await OpenAlexClient().find_organisations("grid flexibility")
    assert [(o.name, o.type) for o in orgs] == [("Uni A", "HE"), ("Lab B", "RES")]  # US dropped


def test_parse_arxiv_feed():
    xml = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <id>http://arxiv.org/abs/2611.00001v1</id><published>2026-11-01T00:00:00Z</published>
      <title>Grid  AI</title><summary>We study grids.</summary>
      <author><name>A. Author</name></author></entry></feed>"""
    [p] = parse_feed(xml)
    assert p.id == "2611.00001v1" and p.year == 2026 and p.title == "Grid AI"
    assert p.url == "https://arxiv.org/abs/2611.00001v1"


# --- RAG ------------------------------------------------------------------------------------


def test_chunk_text_overlaps():
    text = "word " * 2000  # 10,000 chars
    chunks = chunk_text(text)
    assert len(chunks) == 4 and all(len(c) <= 3200 for c in chunks)
    assert chunk_text("short") == ["short"]


async def test_rag_dedup_and_keyword_search_without_llm(clean_db):
    docs = [
        DocIn(
            source="paper",
            ref="W1",
            title="Grid flexibility forecasting",
            text="Forecasting flexibility in smart grids.",
        ),  # noqa: E501
        DocIn(
            source="funded_project",
            ref="P1",
            title="SOILX",
            text="Soil moisture sensors.",
            workspace_id="w1",
        ),  # noqa: E501
    ]
    await add_documents(docs)
    await add_documents(docs)  # same content: no duplicates
    async with clean_db.connection() as conn:
        count = (await (await conn.execute("SELECT count(*) FROM documents")).fetchone())[0]
    assert count == 2
    hits, _ = await search_knowledge("grid flexibility", "w2")
    assert [h.ref for h in hits] == ["W1"]
    hits, _ = await search_knowledge("soil sensors", "w2")
    assert hits == []  # another workspace's Funded Project is not visible
    hits, _ = await search_knowledge("soil sensors", "w1")
    assert [h.ref for h in hits] == ["P1"]


# --- tools and the agent loop -------------------------------------------------------------


def make_ctx(thread: str) -> AgentContext:
    target = Target(id="gen-RIA", title="General", meta="RIA", rules=GENERAL["gen-RIA"]["rules"])
    ctx = AgentContext(
        workspace_id="w1", target=target, context_text="Call: test", query_text="grid"
    )
    set_ctx(thread, ctx)
    return ctx


async def test_check_eligibility_tool():
    make_ctx("t-elig")
    out = await agent_tools.check_eligibility.ainvoke(
        {"partners": [{"country": "DE", "status": "MS", "type": "SME"}]},
        config={"configurable": {"thread_id": "t-elig"}},
    )
    assert out.startswith("Eligible: False")


class ScriptedModel:
    """Fake chat model: first asks for a tool, then answers; structured output is fixed."""

    def __init__(self):
        self.calls = 0

    def bind_tools(self, tools):
        return self

    async def ainvoke(self, messages, config=None):
        self.calls += 1
        if self.calls == 1:
            return AIMessage(
                "",
                tool_calls=[
                    {
                        "name": "check_eligibility",
                        "id": "c1",
                        "args": {
                            "partners": [
                                {"country": "DE", "status": "MS", "type": "HE", "gep": True}
                            ]
                        },
                    }
                ],
            )  # noqa: E501
        assert any(m.type == "tool" for m in messages)  # the tool result came back
        return AIMessage(
            "Done.", usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
        )  # noqa: E501

    def with_structured_output(self, schema, **kw):
        class S:
            async def ainvoke(self, messages, config=None):
                return {
                    "parsed": KeyAnswers(answers=[KeyAnswer(key="why", answer="Because.")]),
                    "raw": AIMessage(""),
                }  # noqa: E501

        return S()


async def test_agent_graph_calls_tool_then_returns_structured_result(db, monkeypatch):
    from app.db.database import resolve_database_url

    await runtime.init_runtime(resolve_database_url())
    model = ScriptedModel()
    monkeypatch.setattr("app.graphs.react.get_chat_model", lambda *a, **k: model)
    graph = build_agent_graph("test", "You test.", [agent_tools.check_eligibility], KeyAnswers)
    make_ctx("t-graph")
    out = await graph.ainvoke(
        {"messages": [HumanMessage("go")], "tool_calls": 0, "result": None},
        {"configurable": {"thread_id": "t-graph"}},
    )
    assert out["result"] == {"answers": [{"key": "why", "answer": "Because."}]}
    assert out["tool_calls"] == 1 and out["usage"]["input_tokens"] == 10


def test_apply_results_and_task_messages():
    ws = Workspace(id="w1")
    actions.apply_result(ws, "key_questions", {"answers": [{"key": "now", "answer": "A"}]}, {})
    assert ws.agent_data["kq_answers"] == {"now": "A"}
    actions.apply_result(ws, "ideas", {"ideas": [{"title": str(i)} for i in range(5)]}, {})
    assert len(ws.agent_data["ideas"]) == 3
    ctx = make_ctx("t-msg")
    text = actions.task_message("key_questions", ws, ctx, {"keys": ["now"]})
    assert "now: Why now?" in text and "why:" not in text
