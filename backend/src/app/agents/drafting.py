"""Drafting graph for the Pager-Proposal and the Four Page Proposal, with the Evaluator 🧑‍⚖️.

write_sea ─▶ write_pm ─▶ evaluate ─▶ review (interrupt: the user decides)
                ▲                         │ revise (feedback, ≤ 3 rounds)
                └──── revise (owner only) ◀┘ accept / proceed / terminate ─▶ END

The Pager has 8 parts; SEA and PM write theirs in a fixed writing order (see PAGER_ORDER_*), and
the parts are shown in their numbered order. Parts 1 and 8 come from the call and the Planner,
without an LLM. The Four Page Proposal has an Abstract and parts B1, B2 (SEA) and B3 (PM).
"""

import json
from functools import lru_cache
from typing import Annotated, Literal, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from pydantic import BaseModel, Field

from app.agents.context import current_ctx
from app.agents.planner import plan
from app.config import BACKEND_DIR
from app.domain.budget import main_costs_text
from app.domain.calls import Call
from app.domain.money import euro
from app.domain.work_plan import section3_text
from app.graphs import runtime
from app.graphs.react import merge_usage
from app.llm import Usage, structured_call
from app.prompts import data_block, render
from app.rag import search_knowledge

MAX_REVISIONS = 3

# key, heading, owner (sea / pm / auto), what to write
PAGER_PARTS = [
    ("topic", "1. Call topic and funding scheme", "auto", ""),
    ("title", "2. Title and acronym", "sea", "A short project title and an acronym."),
    (
        "objective",
        "3. Objective",
        "sea",
        "The overall objective in 2–3 measurable sentences, linked to the Expected Outcomes.",
    ),
    (
        "background",
        "4. Background: the five key questions",
        "sea",
        "Short answers to the five key questions of the Best Idea tab.",
    ),
    (
        "results",
        "5. Expected results and Lead Users",
        "sea",
        "The concrete results and who will use them, linked to the call's Expected Outcomes.",
    ),
    (
        "phases",
        "6. Work phases",
        "pm",
        "A short list of the work phases, based on the work packages.",
    ),
    (
        "organisations",
        "7. Partners and roles",
        "pm",
        "A short list of the partners and their roles.",
    ),
    ("costs", "8. Costs and duration", "auto", ""),
]
PAGER_ORDER_SEA = ["results", "background", "title", "objective"]  # writing order
PAGER_ORDER_PM = ["phases", "organisations"]

FOUR_PARTS = [
    (
        "abstract",
        "Abstract",
        "pm",
        "About 500 words: a condensed version of the 8 Pager parts, 1–3 sentences each. Condense the accepted Pager when one is given.",
    ),
    (
        "b1",
        "B1 Excellence",
        "sea",
        "About 500 words: objectives and ambition, progress beyond the state of the art (with citations), methodology.",
    ),
    (
        "b2",
        "B2 Impact",
        "sea",
        "About 500 words, clear and persuasive: expected outcomes and impacts, Lead Users, pathways with measurable targets, dissemination, exploitation and communication.",
    ),
    (
        "b3",
        "B3 Implementation",
        "pm",
        "About 500 words: work plan and phases, consortium and roles, resources and budget, main risks and mitigation.",
    ),
]


class Part(BaseModel):
    key: str = Field(description="The part key exactly as given")
    paras: list[str] = Field(description="Paragraphs or list lines of this part")


class WrittenParts(BaseModel):
    parts: list[Part]


class OutcomeCheck(BaseModel):
    outcome: str
    status: Literal["covered", "partly", "missing"]
    where: str = Field(description="Which part covers it, or what is missing")


class Weakness(BaseModel):
    criterion: Literal["Excellence", "Impact", "Implementation"]
    part: str = Field(description="The part key the weakness is in")
    owner: Literal["sea", "pm"]
    issue: str
    fix: str


class Evaluation(BaseModel):
    excellence: float = Field(description="0 to 5 in half points")
    impact: float = Field(description="0 to 5 in half points")
    implementation: float = Field(description="0 to 5 in half points")
    outcomes: list[OutcomeCheck]
    strengths: list[str]
    weaknesses: list[Weakness]
    summary: str = Field(description="Two sentences, like an Evaluation Summary Report")


def merge_parts(a: dict | None, b: dict | None) -> dict:
    return {**(a or {}), **(b or {})}


class DraftState(TypedDict, total=False):
    kind: str  # pager | four
    parts: Annotated[dict, merge_parts]
    title: str
    evaluations: list
    feedback: list
    revisions: int
    decision: str
    usage: Annotated[dict, merge_usage]
    result: dict | None


PRIVATE_STRUCTURE = BACKEND_DIR / "private" / "proposal_structure.json"


@lru_cache
def private_structure() -> dict:
    """Optional local guidance (git-ignored): headings, briefs and writing order."""
    try:
        return json.loads(PRIVATE_STRUCTURE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def parts_spec(kind: str) -> list[tuple]:
    base = PAGER_PARTS if kind == "pager" else FOUR_PARTS
    custom = (private_structure().get(kind) or {}).get("parts") or {}
    out = []
    for key, heading, owner, brief in base:
        c = custom.get(key) or {}
        extra = c.get("brief", "")
        out.append((key, c.get("heading", heading), owner, f"{brief} {extra}".strip()))
    return out


def writing_order(kind: str, owner: str) -> list[str]:
    if kind != "pager":
        return ["b1", "b2"] if owner == "sea" else ["b3", "abstract"]
    custom = private_structure().get("pager") or {}
    default = PAGER_ORDER_SEA if owner == "sea" else PAGER_ORDER_PM
    return custom.get(f"order_{owner}") or default


def structure_note(kind: str) -> str:
    return str((private_structure().get(kind) or {}).get("note", ""))


def impact_method() -> str:
    """Optional local method for writing impact (steps and pitfalls), as prompt text."""
    m = private_structure().get("impact_method") or {}
    steps = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(m.get("steps") or []))
    if not steps:
        return ""
    pitfalls = "\n".join(f"- {s}" for s in m.get("pitfalls") or [])
    return f"Method for impact:\n{steps}" + (f"\nAvoid:\n{pitfalls}" if pitfalls else "")


def evaluator_checks() -> str:
    """Optional local checklist per criterion for the Evaluator."""
    checks = private_structure().get("evaluator_checks") or {}
    return "\n".join(f"- {k.capitalize()}: {v}" for k, v in checks.items())


def round_score(x: float) -> float:
    return max(0.0, min(5.0, round(x * 2) / 2))


def recommendation(ev: dict) -> str:
    ok = min(ev["excellence"], ev["impact"], ev["implementation"]) >= 3 and ev["total"] >= 10
    return "proceed" if ok else "revise"


async def judge_draft(
    kind: str, title: str, call: Call | None, tables: str, parts: dict, model_key: str | None
) -> tuple[dict, Usage]:
    """The Evaluator's rubric: scores a Pager ("pager") or Four Page ("four") draft, `parts`
    being part key -> paragraphs, against the call. `model_key` picks the judge: the evals ask a
    second model from another provider with the same rubric (ticket 23)."""
    spec = parts_spec(kind)
    draft = "\n\n".join(f"[{k}] {h}\n" + "\n".join(parts.get(k, [])) for k, h, _, _ in spec)
    call_text = (
        f"{title}\nExpected Outcome: {call.expected_outcome[:3000]}\nScope: {call.scope[:2000]}"
        if call
        else f"{title} (general rules, no specific call)"
    )
    owners = ", ".join(f"{k}={o}" for k, _, o, _ in spec if o != "auto")
    rule = "\n\n" + render("evaluator_section3") if tables else ""
    ev, usage = await structured_call(
        Evaluation,
        render(
            "evaluator",
            kind="Pager-Proposal (a short one-page draft: judge it as such)"
            if kind == "pager"
            else "Four Page Proposal",
            owners=owners,
        )
        + (f"\n\nAlso check:\n{checks}" if (checks := evaluator_checks()) else "")
        + rule,
        data_block("call", call_text)
        + "\n\n"
        + (data_block("Part B section 3 tables", tables) + "\n\n" if tables else "")
        + data_block("draft", draft),
        model_key=model_key,
    )
    d = ev.model_dump()
    for k in ("excellence", "impact", "implementation"):
        d[k] = round_score(d[k])
    d["total"] = d["excellence"] + d["impact"] + d["implementation"]
    d["recommendation"] = recommendation(d)
    return d, usage


async def _workspace_and_call():
    from app.db import repositories as repo  # local import: avoids a cycle at import time

    ctx = current_ctx()
    ws = await repo.get_workspace(ctx.workspace_id)
    return ctx, ws, ctx.target.call


def auto_parts(kind: str, ws, call, target) -> dict:
    """Parts written from data, without an LLM."""
    if kind == "pager":
        if call:
            topic = (
                f"{call.id}: {call.title}. {call.programme} {call.action_type}"
                + (f", {call.budget_text} per project" if call.budget_text else "")
                + (f", deadline {call.deadline_text}" if call.deadline_text else "")
                + "."
            )
        else:
            topic = f"{target.title} ({target.meta}). Select a specific call for its topic."
        p = plan(ws, call)
        if not p.total_costs:  # no budget yet: "€0" reads as a project without resources
            costs = f"Duration: {ws.duration} months. The budget is not planned yet" + (
                f"; the call budget per project is {call.budget_text}."
                if call and call.budget_text
                else "."
            )
            return {"topic": [topic], "costs": [costs]}
        costs = (
            f"Duration: {ws.duration} months. Total costs: {euro(p.total_costs)}. "
            f"Requested EU contribution: {euro(p.total_eu)}"
            + (
                f" (call budget per project: {call.budget_text})."
                if call and call.budget_text
                else "."
            )  # noqa: E501
        )
        main = main_costs_text(p.budget.total)  # ticket 15: the largest cost categories
        return {"topic": [topic], "costs": [costs, main] if main else [costs]}
    return {}


def accepted_pager_text(ws) -> str:
    """The accepted Pager for the same call, as text (the Four Page Abstract condenses it)."""
    pager = (ws.agent_data.get("pager") or {}) if ws else {}
    if pager.get("status") != "accepted" or pager.get("for_target") != ws.target:
        return ""
    return "\n".join(
        [pager.get("title", "")]
        + [f"{p['heading']}: {' '.join(p['paras'])}" for p in pager["parts"]]
    )


async def _evidence(ctx, query: str) -> str:
    call_id = ctx.target.call.id if ctx.target.call else ""
    hits, _ = await search_knowledge(query, ctx.workspace_id, k=6, call_id=call_id)
    return "\n".join(f"- {h.citation or h.title}: {h.chunk[:400]}" for h in hits) or "none"


async def _write(owner: str, keys: list[str], kind: str, state: DraftState, config) -> dict:
    ctx, ws, call = await _workspace_and_call()
    spec = {k: (h, w) for k, h, o, w in parts_spec(kind)}
    persona = render("scientific_excellence" if owner == "sea" else "project_manager")
    written = "\n".join(
        f"{spec[k][0]}: {' '.join(v)}" for k, v in (state.get("parts") or {}).items() if k in spec
    )
    feedback = [w for w in state.get("feedback") or [] if w.get("owner") == owner]
    task = render(
        "task_draft",
        kind="Pager-Proposal (one page)" if kind == "pager" else "Four Page Proposal",
        parts="\n".join(f"- key `{k}` — {spec[k][0]}: {spec[k][1]}" for k in keys),
        feedback="\n".join(f"- [{w['part']}] {w['issue']} → {w['fix']}" for w in feedback)
        or "none (first version)",
    )
    note = structure_note(kind)
    if note:
        task += f"\n\nGuidance for this document: {note}"
    method = impact_method() if {"b2", "results"} & set(keys) else ""
    if method:
        task += f"\n\n{method}"
    pager_text = accepted_pager_text(ws) if kind == "four" and "abstract" in keys else ""
    tables = section3_text(ws) if "b3" in keys and ws else ""
    if tables:
        task += "\n\n" + render("b3_section3")
    user = (
        (data_block("accepted Pager-Proposal", pager_text[:12000]) + "\n\n" if pager_text else "")
        + (data_block("Part B section 3 tables", tables) + "\n\n" if tables else "")
        + data_block("always fed", ctx.context_text)
        + "\n\n"
        + data_block("parts already written", written or "none")
        + "\n\n"
        + data_block("evidence from the knowledge base", await _evidence(ctx, ctx.query_text))
        + "\n\n"
        + task
    )
    out, usage = await structured_call(WrittenParts, persona, user, model_key=ctx.model)
    parts = {p.key: p.paras for p in out.parts if p.key in keys}
    return {"parts": parts, "usage": usage.model_dump()}


def build_draft_graph():
    async def write_auto(state: DraftState, config: RunnableConfig) -> dict:
        ctx, ws, call = await _workspace_and_call()
        return {"parts": auto_parts(state["kind"], ws, call, ctx.target), "revisions": 0}

    async def write_sea(state: DraftState, config: RunnableConfig) -> dict:
        keys = writing_order(state["kind"], "sea")
        if state.get("feedback"):
            keys = [k for k in keys if any(w["part"] == k for w in state["feedback"])] or []
        if not keys:
            return {}
        return await _write("sea", keys, state["kind"], state, config)

    async def write_pm(state: DraftState, config: RunnableConfig) -> dict:
        keys = writing_order(state["kind"], "pm")
        if state.get("feedback"):
            keys = [k for k in keys if any(w["part"] == k for w in state["feedback"])] or []
        if not keys:
            return {}
        return await _write("pm", keys, state["kind"], state, config)

    async def evaluate(state: DraftState, config: RunnableConfig) -> dict:
        ctx, ws, call = await _workspace_and_call()
        tables = section3_text(ws) if state["kind"] == "four" and ws else ""
        d, usage = await judge_draft(
            state["kind"], ctx.target.title, call, tables, state["parts"], ctx.model
        )
        d["round"] = len(state.get("evaluations") or []) + 1
        return {"evaluations": [*(state.get("evaluations") or []), d], "usage": usage.model_dump()}

    def snapshot(state: DraftState) -> dict:
        spec = parts_spec(state["kind"])
        parts = [
            {"key": k, "heading": h, "by": o, "paras": state["parts"].get(k, [])}
            for k, h, o, _ in spec
        ]
        title_paras = state["parts"].get("title") or state["parts"].get("abstract") or []
        title = title_paras[0] if title_paras else ""
        return {"kind": state["kind"], "title": title, "parts": parts,
                "evaluations": state.get("evaluations") or []}  # fmt: skip

    async def review(state: DraftState, config: RunnableConfig) -> dict:
        can_revise = state.get("revisions", 0) < MAX_REVISIONS
        decision = interrupt(
            {
                "type": "draft_review",
                "draft": snapshot(state),
                "can_revise": can_revise,
                "options": (["proceed", "revise", "terminate"] if state["kind"] == "four"
                            else ["accept", "revise"]),
            }
        )  # fmt: skip
        choice = (decision or {}).get("decision", "accept")
        if choice == "revise" and can_revise:
            feedback = decision.get("weaknesses") or state["evaluations"][-1]["weaknesses"]
            return {"decision": "revise", "feedback": feedback,
                    "revisions": state.get("revisions", 0) + 1}  # fmt: skip
        status = {"terminate": "terminated"}.get(choice, "accepted")
        return {"decision": status, "result": {**snapshot(state), "status": status}}

    def after_review(state: DraftState) -> str:
        return "write_sea" if state.get("decision") == "revise" else END

    g = StateGraph(DraftState)
    g.add_node("write_auto", write_auto)
    g.add_node("write_sea", write_sea)
    g.add_node("write_pm", write_pm)
    g.add_node("evaluate", evaluate)
    g.add_node("review", review)
    g.add_edge(START, "write_auto")
    g.add_edge("write_auto", "write_sea")
    g.add_edge("write_sea", "write_pm")
    g.add_edge("write_pm", "evaluate")
    g.add_edge("evaluate", "review")
    g.add_conditional_edges("review", after_review)
    return g.compile(checkpointer=runtime.checkpointer(), name="drafting")


def usage_of(values: dict) -> Usage:
    u = values.get("usage") or {}
    return Usage(**{k: u.get(k, 0) for k in Usage.model_fields})
