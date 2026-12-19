"""Actions of the Scientific Excellence ⚛️🤖 and Project Manager 🧭🤖 agents.

One compiled graph per Action (ADR 0001). An Action is a pipeline of stages; Best Partners is
SEA → PM. Events are streamed (progress, token, interrupt, result, error); a paused stage
(arXiv consent) resumes with `resume_action`.
"""

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import aclosing
from dataclasses import dataclass, field
from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command
from pydantic import ValidationError

from app.agents import preview
from app.agents import project_list as plist
from app.agents.call_brief import brief_text, get_call_brief
from app.agents.call_rules import resolve_target
from app.agents.citations import flag_ideas
from app.agents.context import (
    KEY_QUESTIONS,
    AgentContext,
    agent_context,
    arxiv_gate,
    build_context,
    query_text,
)
from app.agents.drafting import build_draft_graph, impact_method
from app.agents.guard import check_message, check_rate_limit
from app.agents.schemas import (
    BudgetEstimate,
    BudgetJustification,
    IdeaAssessment,
    Ideas,
    ImpactPlan,
    KeyAnswers,
    PartnerNeeds,
    PartnerPlan,
    WorkPlan,
)
from app.clients.openalex import OpenAlexClient
from app.config import get_settings
from app.db import repositories as repo
from app.domain.agent_data import IMPACT_REPAIRED, read_agent_data
from app.domain.budget import CostItem, budget, person_months
from app.domain.calls import Call
from app.domain.limits import FOCUS_MAX, MESSAGE_MAX, check_text
from app.domain.money import euro
from app.domain.trl import effective_trl
from app.domain.work_plan import WORK_PLAN_REPAIRED, section3_text, tables_from_draft
from app.domain.workspace import (
    ORG_KIND,
    WorkPackage,
    Workspace,
    active_call,
    partner_label,
    partner_numbers,
    switch_call,
)
from app.errors import (
    AppError,
    CallChangedError,
    ExternalAPIError,
    ForbiddenError,
    LLMOutputError,
    UserInputError,
)
from app.graphs import runtime
from app.graphs.react import build_agent_graph
from app.llm import FallbackLog, Usage, fallback_notice, track_fallbacks
from app.prompts import data_block, render
from app.tools import agent_tools as T

log = logging.getLogger(__name__)

BANDS = {
    "low": ("Fundamental research", 3, 6),
    "mid": ("Validation and demonstration", 4, 9),
    "high": ("Deployment and market", 5, 12),
}


def band_for(trl_target: int) -> tuple[str, int, int]:
    return BANDS["low"] if trl_target <= 3 else BANDS["mid"] if trl_target <= 6 else BANDS["high"]


@dataclass
class Stage:
    key: str
    agent: str  # sea | pm | draft
    graph: Any
    chat: bool = False


@dataclass
class Graphs:
    stages: dict[str, Stage] = field(default_factory=dict)


_graphs: Graphs | None = None


def graphs() -> Graphs:
    """Compile the Action graphs once (after the LangGraph runtime is ready)."""
    global _graphs
    if _graphs is None:
        sea, pm = render("scientific_excellence"), render("project_manager")
        sea_all = T.SEA_TOOLS + T.ARXIV_TOOLS
        g = Graphs()
        g.stages = {
            "sea_partners": Stage(
                "sea_partners", "sea", build_agent_graph("sea_partners", sea, sea_all, PartnerNeeds)
            ),  # noqa: E501
            "pm_partners": Stage(
                "pm_partners", "pm", build_agent_graph("pm_partners", pm, T.PM_TOOLS, PartnerPlan)
            ),  # noqa: E501
            "ideas": Stage(
                "ideas", "sea", build_agent_graph("sea_ideas", sea, sea_all, Ideas, check=True)
            ),
            "assess_idea": Stage(
                "assess_idea",
                "sea",
                build_agent_graph("sea_assess_idea", sea, sea_all, IdeaAssessment, check=True),
            ),
            "key_questions": Stage(
                "key_questions",
                "sea",
                build_agent_graph("sea_key_questions", sea, sea_all, KeyAnswers),
            ),  # noqa: E501
            "chat_sea": Stage(
                "chat_sea",
                "sea",
                build_agent_graph(
                    "sea_chat", sea + "\n\n" + render("chat_sea", focus=""), sea_all, chat=True
                ),
                chat=True,
            ),  # noqa: E501
            "chat_pm": Stage(
                "chat_pm",
                "pm",
                build_agent_graph(
                    "pm_chat", pm + "\n\n" + render("chat_pm"), T.PM_TOOLS, chat=True
                ),
                chat=True,
            ),  # noqa: E501
        }
        g.stages["impact"] = Stage(
            "impact",
            "sea",
            build_agent_graph("sea_impact", sea, sea_all, ImpactPlan, check=True),
        )
        g.stages["work_plan"] = Stage(
            "work_plan", "pm", build_agent_graph("pm_work_plan", pm, T.PM_TOOLS, WorkPlan)
        )
        g.stages["budget_justification"] = Stage(
            "budget_justification",
            "pm",
            build_agent_graph("pm_budget_justification", pm, T.PM_TOOLS, BudgetJustification),
        )
        g.stages["budget_estimate"] = Stage(
            "budget_estimate",
            "pm",
            build_agent_graph("pm_budget_estimate", pm, T.PM_TOOLS, BudgetEstimate),
        )
        drafting = build_draft_graph()
        g.stages["pager"] = Stage("pager", "draft", drafting)
        g.stages["four"] = Stage("four", "draft", drafting)
        _graphs = g
    return _graphs


AGENT_LABEL = {
    "sea": "⚛️🤖 Scientific Excellence Agent is working…",
    "pm": "🧭🤖 Project Manager Agent is working…",
    "draft": "⚛️🤖 and 🧭🤖 are writing; then the 🧑‍⚖️ Evaluator scores the draft…",
}
DRAFT_STAGES = {"pager", "four"}
CHECKING_CITATIONS = "🔎 Checking that every cited paper exists in OpenAlex…"

GUARD_DOWN_NOTE = (
    "⚠️ The safety check is unavailable right now, so this answer uses only your Workspace "
    "data, without tools."
)
GUARD_DOWN_REFUSAL = (
    "The safety check for messages is unavailable right now, so this request was not run. "
    "Please try again in a few minutes."
)

GuardPolicy = Literal["none", "restricted", "refuse"]


@dataclass(frozen=True)
class Pipeline:
    """An Action: its stages in order, and what the guard does with its free text.

    guard="none": the Action takes no free text. "restricted": the guard checks the message;
    when the guard is down (fails closed) the run answers from Workspace data without tools.
    "refuse": the guard checks the text; when the guard is down the Action is refused (an idea
    assessment writes key answers, so it never runs unchecked)."""

    stages: tuple[str, ...]
    guard: GuardPolicy = "none"


PIPELINES = {
    "best_partners": Pipeline(("sea_partners", "pm_partners")),
    "ideas": Pipeline(("ideas",)),
    "key_questions": Pipeline(("key_questions",)),
    "chat_sea": Pipeline(("chat_sea",), guard="restricted"),
    "chat_pm": Pipeline(("chat_pm",), guard="restricted"),
    "pager": Pipeline(("pager",)),
    "four": Pipeline(("four",)),
    "impact": Pipeline(("impact",)),
    "work_plan": Pipeline(("work_plan",)),
    "budget_justification": Pipeline(("budget_justification",)),
    "budget_estimate": Pipeline(("budget_estimate",)),
    "assess_idea": Pipeline(("assess_idea",), guard="refuse"),
}

NOTHING_TO_JUSTIFY = (
    "There are no costs to justify yet. Add staff effort in 🗓️ Management and Implementation "
    "and monthly personnel rates in the budget first."
)
CLOSED_BUDGET = "A closed call has no budget planning, so there is nothing to justify."


def justification_items(ws: Workspace, call: Call | None) -> list[CostItem]:
    """The main cost items the budget justification explains; refused (no LLM cost) when the
    budget has none."""
    money = budget(ws, call)
    if money.closed:
        raise UserInputError(CLOSED_BUDGET)
    if not money.items:
        raise UserInputError(NOTHING_TO_JUSTIFY)
    return money.items


def partner_list_text(ws: Workspace) -> str:
    """Partner numbers (list positions, the keys of the agent's answer) and their labels. The
    label is quoted: an unnamed partner's label has its beneficiary number, not this one (C67)."""
    return ", ".join(
        f'Partner number {i + 1} = "{partner_label(ws.partners, p)}"'
        + (f" (skills and expertise: {p.skills.strip()})" if p.skills.strip() else "")
        for i, p in enumerate(ws.partners)
    )


async def make_context(ws: Workspace, model: str | None) -> AgentContext:
    target, _ = await resolve_target(ws.target, model)
    memories = [m["fact"] for m in await T.memories_for(ws.id, ws.target)]
    topic_field = ""
    if target.call and target.call.cluster not in {"4", "5"} and target.call.programme == "HORIZON":
        try:
            topic = await OpenAlexClient().resolve_topic(target.title)
            topic_field = topic.field if topic else ""
        except ExternalAPIError:
            topic_field = ""
    context_text = build_context(ws, target, memories)
    if target.call:
        brief, _ = await get_call_brief(target.call, model)
        lines = brief_text(brief)
        if lines:
            context_text += "\nCall brief (Excellence and Impact must follow it):\n" + lines
    items = await plist.list_items(ws.id, ws.target)
    if items:
        context_text += "\nProject list (take it into account): " + plist.items_text(items)
    return AgentContext(
        workspace_id=ws.id,
        model=model,
        target=target,
        context_text=context_text,
        query_text=query_text(ws, target),
        use_arxiv=arxiv_gate(target.call, topic_field),
        partner_countries=[p.country for p in ws.partners if p.country],
    )


def chat_message(params: dict) -> str:
    message = str(params.get("message") or "").strip()
    if not message:
        raise UserInputError("Type a message first.", field="message")
    if len(message) > MESSAGE_MAX:
        raise UserInputError(f"Please keep messages under {MESSAGE_MAX:,} characters.",
                             field="message")  # fmt: skip
    focus = str(params.get("focus") or "")
    check_text(focus, "The idea in focus", FOCUS_MAX, "focus")
    if focus:
        message = f"(We are discussing the idea: {focus})\n{message}"
    return message


def task_message(stage: str, ws: Workspace, ctx: AgentContext | None, params: dict) -> str:
    if stage in ("chat_sea", "chat_pm") or ctx is None:
        return chat_message(params)
    rules = ctx.target.rules
    trl = effective_trl(ws, ctx.target.call)
    name, lo, hi = band_for(trl.target) if trl.target else BANDS["mid"]
    if stage == "sea_partners":
        required = ", ".join(r.label for r in rules.require) or "none"
        return render(
            "task_sea_partners",
            legal_rule=rules.text[0] if rules.text else "none",
            required=required,
            trl_target=f"TRL {trl.target}" if trl.target else "not stated by the call",
            band=name,
        )
    if stage == "pm_partners":
        return render(
            "task_pm_partners",
            sea_result=str(ws.agent_data.get("sea_partners", {})),
            band_range=f"{lo}–{hi} partners",
        )
    if stage == "ideas":
        return render("task_ideas")
    if stage == "assess_idea":
        return render("task_assess_idea", idea=chat_message(params))
    if stage == "key_questions":
        keys = params.get("keys") or [k for k, _, _ in KEY_QUESTIONS]
        qs = "\n".join(
            f"{k}: {q} ({hint})"
            + (f" Partners say: {ws.key_answers[k]}" if ws.key_answers.get(k, "").strip() else "")
            for k, q, hint in KEY_QUESTIONS
            if k in keys
        )
        return render("task_key_questions", questions=qs)
    if stage == "impact":
        method = impact_method()
        return render("task_impact") + (f"\n\n{method}" if method else "")
    if stage == "work_plan":
        wps = "; ".join(f"WP{i + 1} {w.name} M{w.start}-M{w.end}" for i, w in enumerate(ws.wps))
        return render("task_work_plan", duration=ws.duration, partners=partner_list_text(ws),
                      wps=wps)  # fmt: skip
    if stage == "budget_estimate":
        return render("task_budget_estimate", **estimate_inputs(ws))
    if stage == "budget_justification":
        number = partner_numbers(ws.partners)
        items = "\n".join(
            f"- Partner number {number[i.partner]}, {i.category} ({i.label}): {euro(i.amount)}"
            + (f", effort in {', '.join(i.wps)}" if i.wps else "")
            for i in justification_items(ws, ctx.target.call)
        )
        task = render("task_budget_justification", duration=ws.duration,
                      partners=partner_list_text(ws), items=items)  # fmt: skip
        tables = section3_text(ws)
        return (data_block("Part B section 3 tables", tables) + "\n\n" if tables else "") + task
    return chat_message(params)


def apply_result(
    ws: Workspace, stage: str, result: dict | None, params: dict, call: Call | None = None
) -> None:
    if result is None:
        return
    required = {"ideas": "ideas", "impact": "outcomes"}  # an empty answer is a failed answer
    if stage in required and not result.get(required[stage]):
        raise LLMOutputError(detail=f"{stage}: empty '{required[stage]}'")
    data = ws.agent_data
    if stage == "sea_partners":
        data["sea_partners"] = result
        data.pop("pm_partners", None)
        data["partners_for"] = ws.target
    elif stage == "pm_partners":
        data["pm_partners"] = result
    elif stage == "ideas":
        data["ideas"] = result.get("ideas", [])[:3]
        data.pop("focus_idea", None)
    elif stage in DRAFT_STAGES:
        data[stage] = {**result, "for_target": ws.target}
    elif stage == "assess_idea":
        data["idea_assessment"] = result
        answers = dict(data.get("kq_answers") or {})
        for item in result.get("key_answers", []):
            answers[item["key"]] = item["answer"]
        data["kq_answers"] = answers
    elif stage == "impact":
        data["impact_plan"] = result
        data.pop(IMPACT_REPAIRED, None)
    elif stage == "work_plan":
        apply_work_plan(ws, result)
    elif stage == "budget_justification":
        apply_justification(ws, result, call)
    elif stage == "budget_estimate":
        apply_estimate(ws, result)
    elif stage == "key_questions":
        answers = dict(data.get("kq_answers") or {})
        for item in result.get("answers", []):
            answers[item["key"]] = item["answer"]
        data["kq_answers"] = answers


def apply_work_plan(ws: Workspace, result: dict) -> None:
    """The PM's draft replaces the work packages (3.1a) and every section 3 table; the user
    edits them afterwards. A draft without work packages, or one the tables refuse, is a failed
    answer (LLMOutputError)."""
    if not result.get("work_packages"):
        raise LLMOutputError(detail="work_plan: no work packages")
    try:
        wps, plan = tables_from_draft(result, [p.id for p in ws.partners], ws.duration)
    except (ValidationError, KeyError, TypeError, ValueError) as e:
        raise LLMOutputError(detail=f"work_plan: {e}") from e
    ws.wps = [WorkPackage.model_validate(w) for w in wps]
    ws.agent_data["work_plan"] = plan
    ws.agent_data.pop(WORK_PLAN_REPAIRED, None)  # the note is about old saves, not a new draft


def apply_justification(ws: Workspace, result: dict, call: Call | None) -> None:
    """Keep one justification per main cost item of the budget, in the budget's order: the first
    text for an item counts and items not in the budget are left out. A saved text the agent did
    not rewrite stays (the user's own, or one whose cost is gone for now); an item without any
    text waits for the user (the budget names it). Nothing usable is a failed answer."""
    items = justification_items(ws, call)
    by_number = {str(n): pid for pid, n in partner_numbers(ws.partners).items()}
    codes = {f"WP{i + 1}" for i in range(len(ws.wps))}
    written: dict[tuple[int, str], dict] = {}
    for row in result.get("items") or []:
        key = (by_number.get(str(row.get("partner"))), row.get("category"))
        if key[0] is not None and str(row.get("justification") or "").strip():
            written.setdefault(key, row)  # type: ignore[arg-type]
    rows = []
    for item in items:
        row = written.get((item.partner, item.category))
        if row is None:
            continue
        wps = [w for w in row.get("wps") or [] if w in codes] or item.wps
        rows.append({"partner": item.partner, "category": item.category, "wps": wps,
                     "justification": str(row["justification"]).strip()})  # fmt: skip
    if not rows:
        raise LLMOutputError(detail="budget_justification: no item of the budget justified")
    new = {(r["partner"], r["category"]) for r in rows}
    saved = ws.agent_data.get("budget_justification")
    kept = [r for r in saved if isinstance(r, dict) and (r.get("partner"), r.get("category"))
            not in new] if isinstance(saved, list) else []  # fmt: skip
    ws.agent_data["budget_justification"] = rows + kept


NO_EFFORT = (
    "Generate the work plan in 🗓️ Management and Implementation first: the budget's "
    "person-months come from its staff effort table (3.1f)."
)


def estimate_inputs(ws: Workspace) -> dict[str, str]:
    """The partners and their person-months for the budget estimate (C81); refuses, before any
    LLM cost, when the work plan has no staff effort yet."""
    plan, _ = read_agent_data("work_plan", ws.agent_data.get("work_plan") or None)
    pms = person_months(ws, plan) if plan else {}
    if not any(pms.values()):
        raise UserInputError(NO_EFFORT, field="work_plan")
    partners = "\n".join(
        f"- {i + 1}: {partner_label(ws.partners, p)}, {ORG_KIND.get(p.type, p.type)}, "
        f"{p.country or 'country not given'}"
        + (f", skills and expertise: {p.skills.strip()}" if p.skills.strip() else "")
        for i, p in enumerate(ws.partners)
    )
    effort = "\n".join(
        f"- {i + 1}: {pms.get(p.id, 0):g} person-months" for i, p in enumerate(ws.partners)
    )
    return {"partners": partners, "effort": effort}


def apply_estimate(ws: Workspace, result: dict) -> None:
    """Keep the estimate by partner id; the page fills only the rates the user left empty."""
    by_number = {str(i + 1): p.id for i, p in enumerate(ws.partners)}
    rates = {}
    for row in result.get("rates") or []:
        pid = by_number.get(str(row.get("partner")).strip())
        rate = row.get("monthly_rate")
        if pid is not None and isinstance(rate, int | float) and 0 < rate <= 100_000:
            rates[str(pid)] = {"rate": round(float(rate)), "reason": str(row.get("reason") or "")}
    if not rates:
        raise LLMOutputError(detail="budget_estimate: no partner's rate estimated")
    ws.agent_data["budget_estimate"] = rates


def thread_for(ws: Workspace, stage: str) -> str:
    if stage in ("chat_sea", "chat_pm"):  # one conversation per call (stale-call fix)
        return f"{ws.id}:chat:{stage[5:]}:{ws.target}"
    return f"{ws.id}:{stage}:{uuid.uuid4().hex[:8]}"


async def _stream_stage(
    stage: Stage, payload: Any, config: dict, ctx: AgentContext
) -> AsyncIterator[dict]:
    """Run one stage with `ctx` as its context; it is removed on finish, error or pause."""
    stream = stage.graph.astream(payload, config, stream_mode=["custom", "messages", "updates"])
    with agent_context(ctx):  # removed after the stream is closed, in this context (C15)
        async with aclosing(stream):
            async for mode, data in stream:
                if mode == "custom":
                    yield data
                elif mode == "messages" and stage.chat:
                    chunk, meta = data
                    if (
                        meta.get("langgraph_node") == "agent"
                        and isinstance(chunk.content, str)
                        and chunk.content
                        and not getattr(chunk, "tool_call_chunks", None)
                    ):
                        yield {"type": "token", "text": chunk.content}
                elif mode == "updates" and "__interrupt__" in data:
                    yield {"type": "interrupt", "value": data["__interrupt__"][0].value}


async def run_action(
    ws: Workspace, action: str, model: str | None, params: dict, *, start: int = 0,
    resume: tuple[str, Any] | None = None, restricted: bool = False,
) -> AsyncIterator[dict]:  # fmt: skip
    """Run (or resume) an Action pipeline, yielding events for the SSE stream.

    `restricted` resumes a paused run that had no tools (C16). When the Workspace is deleted
    while the run works, what the run wrote after the delete is deleted too (C36).

    When the chosen model fails and the fallback model takes over, a 'notice' event says so
    before the fallback's next event (in a chat: before its first token, so the UI can clear a
    broken answer), and the result event repeats it as `model_notice`.
    """
    try:
        with track_fallbacks() as fallbacks:
            run = _run_action(ws, action, model, params, fallbacks, start=start,
                              resume=resume, restricted=restricted)  # fmt: skip
            async with aclosing(run) as stream:  # a closed stream closes the run here (C15)
                async for event in stream:
                    for text in fallbacks.take_notices():
                        yield {"type": "notice", "text": text}
                    if event["type"] == "result":
                        event = {**event, "model_notice": fallbacks.notice}
                    yield event
    finally:
        try:
            if ws.stored_as() is not None and await repo.get_workspace(ws.id) is None:
                await forget_deleted(ws.id)
        except Exception:  # noqa: BLE001 - never hide the run's own error behind a clean-up
            log.exception("Clean-up after a deleted Workspace failed")


async def forget_deleted(workspace_id: str) -> None:
    """Delete again what a run wrote after its Workspace was deleted: memories, checkpoints and
    usage rows (C36). Nobody could reach them, but nothing of a deleted Workspace is kept."""
    await runtime.forget_workspace(workspace_id)
    await repo.delete_workspace(workspace_id)


async def check_still_for(ws: Workspace) -> None:
    """Before an Action saves: its Workspace still exists and still has the call the run worked
    for. A result for another call is dropped (C27), never saved into the new call's keys."""
    current = await repo.get_workspace(ws.id)
    if current is None:
        raise ForbiddenError("This Workspace was deleted.")
    if current.target != ws.target:
        raise CallChangedError(repo.CALL_CHANGED)


async def save_for_call(ws: Workspace, stage: Stage, thread_id: str) -> None:
    """Save a stage's result or pause for the call the run worked for. When the call changed,
    the run is dropped with its checkpoint, which nobody could reach any more (C43). A chat
    keeps its thread: it holds the whole conversation about the other call."""
    try:
        await check_still_for(ws)
        await repo.save_workspace(ws, for_call=ws.target)
    except CallChangedError:
        if not stage.chat:
            await runtime.checkpointer().adelete_thread(thread_id)
        raise


async def _run_action(
    ws: Workspace, action: str, model: str | None, params: dict, fallbacks: FallbackLog, *,
    start: int, resume: tuple[str, Any] | None, restricted: bool,
) -> AsyncIterator[dict]:  # fmt: skip
    if action not in PIPELINES:
        raise UserInputError(f"Unknown action '{action}'.", field="action")
    if active_call(ws) != ws.target:  # results on the top level must belong to this call
        switch_call(ws, ws.target)
    ws.agent_data["active_call"] = ws.target
    if action == "budget_estimate" and resume is None:  # no staff effort yet: no LLM cost
        estimate_inputs(ws)
    if action == "budget_justification" and resume is None:  # nothing to justify: no LLM cost
        justification_items(ws, (await resolve_target(ws.target, model))[0].call)
    if not get_settings().llm_available:
        async for event in run_preview(ws, action, params):
            yield event
        return
    pipeline = PIPELINES[action]
    stages = pipeline.stages
    usage = Usage()
    # restricted: the guard could not check the message, so no tools in this run
    if resume is None:
        await check_rate_limit(ws.id)
        if pipeline.guard != "none":
            text = task_message(action, ws, None, params)  # length checks first (no LLM cost)
            # the message and the idea in focus; the guard logs its own call
            check = await check_message(text, model, workspace_id=ws.id, user_id=None)
            if not check.checked and pipeline.guard == "restricted":
                restricted = True
                yield {"type": "progress", "text": GUARD_DOWN_NOTE}
            elif not check.checked:
                raise ExternalAPIError("guard", GUARD_DOWN_REFUSAL)

    async def run_context() -> AgentContext:
        return (await make_context(ws, model)).model_copy(update={"restricted": restricted})

    ctx = await run_context()
    for index in range(start, len(stages)):
        stage = graphs().stages[stages[index]]
        if resume and index == start:
            thread_id, value = resume
            payload: Any = Command(resume=value)
        elif stage.key in DRAFT_STAGES:
            thread_id = thread_for(ws, stage.key)
            payload = {"kind": stage.key, "parts": {}, "evaluations": [], "feedback": [],
                       "revisions": 0, "result": None}  # fmt: skip
        else:
            thread_id = thread_for(ws, stage.key)
            text = task_message(stage.key, ws, ctx, params)
            payload = {"messages": [HumanMessage(text)], "tool_calls": 0, "result": None}
        config = {"configurable": {"thread_id": thread_id}, "recursion_limit": 60}
        yield {"type": "progress", "text": AGENT_LABEL[stage.agent]}
        pause: dict | None = None
        events = _stream_stage(stage, payload, config, ctx)
        async with aclosing(events):  # closed with the run (C15)
            async for event in events:
                if event["type"] == "interrupt":
                    pause = event
                else:
                    yield event
        # the pause is saved (or dropped with its checkpoint) only after the stream closed:
        # LangGraph writes checkpoints in the background until then (C22, ticket 25)
        if pause is not None:
            ws.agent_data.setdefault("pending", {})[thread_id] = {
                "action": action, "stage": index, "model": model, "params": params,
                "target": ws.target, "restricted": restricted,
            }  # fmt: skip
            value = pause["value"]
            if isinstance(value, dict) and value.get("type") == "draft_review":
                ws.agent_data[stage.key] = {
                    **value["draft"], "status": "in_review", "thread_id": thread_id,
                    "for_target": ws.target, "can_revise": value["can_revise"],
                    "options": value["options"],
                }  # fmt: skip
            await save_for_call(ws, stage, thread_id)
            yield {**pause, "thread_id": thread_id}
            return
        state = await stage.graph.aget_state(config)
        values = state.values
        stage_usage = Usage(**{k: values.get("usage", {}).get(k, 0) for k in Usage.model_fields})
        usage.add(stage_usage)
        await repo.log_usage(
            ws.id,
            stage.key,
            fallbacks.answered_by(model),  # the fallback when the chosen model failed
            stage_usage.input_tokens,
            stage_usage.output_tokens,
            stage_usage.cost_usd,
        )  # noqa: E501
        ws.agent_data.get("pending", {}).pop(thread_id, None)
        if stage.chat:
            last = values["messages"][-1]
            text = last.content if isinstance(last, AIMessage) else ""
            yield {
                "type": "message",
                "text": f"{GUARD_DOWN_NOTE}\n\n{text}" if restricted else text,
            }
            await repo.save_workspace(ws)
        else:
            result = values.get("result")
            if stage.key == "ideas" and result:  # grounding: cited papers exist (ticket 24)
                yield {"type": "progress", "text": CHECKING_CITATIONS}
                result = await flag_ideas(result)
            apply_result(ws, stage.key, result, params, ctx.target.call)
            await save_for_call(ws, stage, thread_id)
        # later stages read earlier results (e.g. PM reads SEA's partners)
        ctx = await run_context()
    yield {
        "type": "result",
        "action": action,
        "agent_data": public_agent_data(ws),
        "wps": [w.model_dump() for w in ws.wps],  # the work plan rewrites them (C21)
        "usage": usage.model_dump(),
    }  # noqa: E501


async def run_preview(ws: Workspace, action: str, params: dict) -> AsyncIterator[dict]:
    """Template answers built from the user's inputs (no AI connection)."""
    target, _ = await resolve_target(ws.target, None)
    yield {"type": "preview", "text": preview.NOTE}
    if action in ("chat_sea", "chat_pm"):
        yield {"type": "message", "text": preview.chat_reply(ws, target, chat_message(params))}
    elif action == "ideas":
        apply_result(ws, "ideas", preview.ideas(ws, target), params)
    elif action == "assess_idea":
        idea = chat_message(params)
        apply_result(ws, "assess_idea", preview.assess_idea(ws, target, idea), params)
    elif action == "key_questions":
        apply_result(
            ws, "key_questions", preview.key_answers(ws, target, params.get("keys") or []), params
        )  # noqa: E501
    elif action == "impact":
        apply_result(ws, "impact", preview.impact_plan(ws, target), params)
    elif action == "work_plan":
        apply_result(ws, "work_plan", preview.work_plan(ws), params)
    elif action == "budget_justification":
        items = justification_items(ws, target.call)
        apply_result(ws, action, preview.budget_justification(ws, items), params, target.call)
    elif action == "budget_estimate":
        apply_result(ws, action, preview.budget_estimate(ws), params)
    elif action in DRAFT_STAGES:
        ws.agent_data[action] = {**preview.draft(action, ws, target), "for_target": ws.target}
    # best_partners: the page already shows the TRL band's default roles in preview mode
    await repo.save_workspace(ws)
    yield {"type": "result", "action": action, "agent_data": public_agent_data(ws),
           "wps": [w.model_dump() for w in ws.wps], "usage": Usage().model_dump(),
           "preview": True}  # fmt: skip


async def resume_action(ws: Workspace, thread_id: str, value: Any) -> AsyncIterator[dict]:
    pending = (ws.agent_data.get("pending") or {}).get(thread_id)
    if not pending:
        raise UserInputError("This paused run no longer exists. Please start it again.")
    if pending.get("target", ws.target) != ws.target:
        raise UserInputError(
            "This paused run belongs to another call. Select that call again to continue it."
        )
    run = run_action(
        ws, pending["action"], pending["model"], pending["params"],
        start=pending["stage"], resume=(thread_id, value),
        restricted=bool(pending.get("restricted")),
    )  # fmt: skip
    async with aclosing(run):  # closed with the stream (C15)
        async for event in run:
            yield event


def public_agent_data(ws: Workspace) -> dict:
    return {k: v for k, v in ws.agent_data.items() if k not in {"pending"}}


async def chat_history(ws: Workspace, agent: str) -> list[dict]:
    stage = graphs().stages["chat_sea" if agent == "sea" else "chat_pm"]
    config = {"configurable": {"thread_id": thread_for(ws, f"chat_{agent}")}}
    state = await stage.graph.aget_state(config)
    out = []
    for m in (state.values or {}).get("messages", []):
        if m.type == "human":
            out.append(
                {
                    "role": "user",
                    "text": str(m.content).split("\n", 1)[-1]
                    if str(m.content).startswith("(We are discussing")
                    else str(m.content),
                }
            )  # noqa: E501
        elif m.type == "ai" and isinstance(m.content, str) and m.content.strip():
            out.append({"role": "agent", "text": m.content})
            fallback = m.response_metadata.get("fallback")
            if fallback:  # the fallback model wrote this answer
                out.append({"role": "notice", "text": fallback_notice(*fallback)})
    return out


async def safe_stream(gen: AsyncIterator[dict]) -> AsyncIterator[dict]:
    """Turn typed errors into an 'error' event with the user's message."""
    try:
        async with aclosing(gen):  # a closed stream closes the run in this context (C15)
            async for event in gen:
                yield event
    except AppError as exc:
        log.warning("Action failed: %s", exc.detail or exc.user_message)
        yield {"type": "error", "code": exc.code, "message": exc.user_message}
    except Exception:  # noqa: BLE001 - last resort: never leak a stack trace to the UI
        log.exception("Action crashed")
        yield {
            "type": "error",
            "code": "app_error",
            "message": "Something went wrong, please try again.",
        }  # noqa: E501
