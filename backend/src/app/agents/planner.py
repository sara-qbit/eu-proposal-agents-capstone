"""Planner 🗺️: rule-based (spec § 5.4). Work plan tips, Preparation countdown and Funding Rules.

Texts and rules are ported word for word from the mockup's renderVals().
"""

import re
from datetime import date, timedelta

from pydantic import BaseModel

from app.domain.agent_data import IMPACT_REPAIRED, StoredWorkPlan, read_agent_data
from app.domain.budget import Budget, budget, funding_for, personnel_costs
from app.domain.calls import Call
from app.domain.trl import ANNEX_B, effective_trl
from app.domain.work_plan import (
    WORK_PLAN_REPAIRED,
    purchase_findings,
    section3_findings,
    staff_and_risk_findings,
)
from app.domain.workspace import Workspace, partner_label

MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
STEPS = [
    (
        12,
        "Form your consortium",
        "Agree the idea, partners and roles, and check eligibility for your call.",
    ),  # noqa: E501
    (10, "Pager-proposal", "A 1–2 page concept that all partners agree on."),
    (
        9,
        "Register every partner",
        "Each organisation needs a Participant Identification Code (PIC) in the EU Funding & Tenders Portal.",
    ),  # noqa: E501
    (8, "Four-page proposal", "Draft the core of Excellence, Impact and Implementation."),
    (
        6,
        "Full proposal draft",
        "Complete the narrative part: work packages, deliverables, milestones and risks.",
    ),  # noqa: E501
    (
        4,
        "Budget and admin data",
        "Collect each partner’s costs and administrative details, then check the budget.",
    ),  # noqa: E501
    (3, "Ethics and security", "Complete the ethics self-assessment and any security questions."),
    (2, "Internal review", "Ask someone outside the writing team to score it like an evaluator."),
    (
        1,
        "Final checks",
        "Page limits, required annexes, Gender Equality Plans and letters of support.",
    ),  # noqa: E501
    (
        0,
        "Submit",
        "Submit early in the portal. You can still resubmit until the deadline; the last version counts.",
    ),  # noqa: E501
]
UNREADABLE = (
    "Some saved {part} rows could not be read ({problem}). "
    "Fix them in the table or ask the agent again; the checks on those rows wait until then."
)


class PlannerOutput(BaseModel):
    tips: list[str]
    impact_tips: list[str] = []
    steps: list[dict]
    prep_done: int
    prep_total: int
    prep_hint: str
    deadline_iso: str
    days_left_label: str
    deadline_note: str
    funding: dict
    budget: Budget  # ticket 14: the 🧾 Financial Administration/Budget tab
    total_costs: float
    total_eu: float
    budget_ok: bool
    budget_msg: str
    trl: dict = {}  # v1.6: where the TRL comes from (call / user / none)


def fmt(d: date) -> str:
    return f"{d.day} {MON[d.month - 1]} {d.year}"


def work_plan_tips(ws: Workspace) -> list[str]:
    partners = ws.partners
    ids = {p.id for p in partners}
    tips = []
    if any(w.lead not in ids for w in ws.wps):
        tips.append("Give every work package a lead partner.")
    leads = {w.lead for w in ws.wps if w.lead in ids}
    idle = [partner_label(partners, p) for p in partners if p.id not in leads]
    if idle:
        tips.append(
            ", ".join(idle) + " doesn’t lead a work package yet. "
            "Evaluators like to see every partner with a clear role."
        )
    names = " | ".join(w.name.lower() for w in ws.wps)
    if not re.search(r"management|coordination", names):
        tips.append(
            "Most projects have a project management work package that runs for the whole project."
        )
    if not re.search(r"dissemination|exploitation|communication", names):
        tips.append(
            "Add a work package for dissemination, exploitation and communication; "
            "it supports your Impact section."
        )
    if any(w.end > ws.duration or w.start > w.end for w in ws.wps):
        tips.append(f"Keep every work package within the project’s {ws.duration} months.")
    tips.append(
        "Link each work package to your objectives. The work plan is scored under Implementation."
    )
    return tips


def work_plan_detail_checks(ws: Workspace) -> list[str]:
    """Checks on the 🗓️ Management and Implementation details (deliverables, effort...)."""
    plan_data, problem = read_agent_data("work_plan", ws.agent_data.get("work_plan") or None)
    if problem:
        return [UNREADABLE.format(part="Management and Implementation", problem=problem)]
    note = ws.agent_data.get(WORK_PLAN_REPAIRED)
    tips = [note] if isinstance(note, str) else []
    if plan_data is None:
        return tips
    plan: StoredWorkPlan = plan_data
    tips += section3_findings(len(ws.wps), ws.duration, plan)
    ids = [p.id for p in ws.partners]
    names = [partner_label(ws.partners, p) for p in ws.partners]
    leads = [ids.index(w.lead) + 1 if w.lead in ids else None for w in ws.wps]
    tips += staff_and_risk_findings(names, leads, plan)
    tips += purchase_findings(list(zip(ids, names, strict=True)), personnel_costs(ws), plan)
    return tips


def impact_checks(ws: Workspace) -> list[str]:
    """Checks on the 🌍 Impact plan."""
    note = ws.agent_data.get(IMPACT_REPAIRED)
    tips = [note] if isinstance(note, str) else []
    plan_data, problem = read_agent_data("impact_plan", ws.agent_data.get("impact_plan") or None)
    if plan_data is None and not problem:
        return tips
    if problem:  # the row checks wait for readable rows; the work package check does not
        tips.append(UNREADABLE.format(part="Impact", problem=problem))
    else:
        if any(not o.result.strip() for o in plan_data.outcomes):
            tips.append("Link every Expected Outcome of the call to at least one project result.")
        if any(not re.search(r"\d", s.target) for s in plan_data.pathway):
            tips.append("Give every KPI in the pathway to impact a target number.")
    names = " | ".join(w.name.lower() for w in ws.wps)
    if not re.search(r"dissemination|exploitation|communication", names):
        tips.append(
            "Your impact plan needs a dissemination, exploitation and communication work package."
        )
    return tips


def plan(ws: Workspace, call: Call | None, today: date | None = None) -> PlannerOutput:
    today = today or date.today()
    # --- Preparation countdown
    override = ws.deadline_override.get(ws.target, "")
    deadline: date | None = None
    if override:
        try:
            deadline = date.fromisoformat(override)
        except ValueError:
            deadline = None
    elif call and call.deadline and not call.closed:
        deadline = call.deadline
    steps = []
    for i, (weeks, title, detail) in enumerate(STEPS):
        when_date = deadline - timedelta(weeks=weeks) if deadline else None
        done = bool(ws.steps_done.get(str(i)))
        if when_date:
            when = ("Deadline · " if weeks == 0 else "By ") + fmt(when_date)
        else:
            when = "Deadline day" if weeks == 0 else f"{weeks} weeks before"
        late = bool(when_date and not done and when_date < today)
        steps.append({"title": title, "detail": detail, "done": done, "when": when, "late": late})
    done_count = sum(1 for s in steps if s["done"])
    nxt = next((s for s in steps if not s["done"]), None)
    hint = (
        f"Next: {nxt['title']} ({nxt['when'][0].lower() + nxt['when'][1:]})."
        if nxt
        else "Every step is done. Good luck with your proposal! 🍀"
    )
    if deadline is None:
        days_label = "No deadline yet"
    else:
        days = (deadline - today).days
        days_label = (
            f"{days} days left"
            if days > 1
            else "1 day left"
            if days == 1
            else "Deadline today"
            if days == 0
            else "Deadline passed"
        )
    if call:
        note = (
            "This call is closed."
            if call.closed
            else f"From the call: {call.deadline_text}. You can change the date."
        )
    else:
        note = "Pick a call above or enter your deadline."
    # --- Funding rules and budget
    fr = funding_for(call, ws.target)
    fr_public = {k: v for k, v in fr.items() if k != "rate"}
    money = budget(ws, call)
    t = effective_trl(ws, call)
    trl = {**t.model_dump(), "annex_b": {str(k): v for k, v in ANNEX_B.items()}}
    return PlannerOutput(
        trl=trl,
        tips=work_plan_tips(ws) + work_plan_detail_checks(ws),
        impact_tips=impact_checks(ws),
        steps=steps,
        prep_done=done_count,
        prep_total=len(steps),
        prep_hint=hint,
        deadline_iso=deadline.isoformat() if deadline else "",
        days_left_label=days_label,
        deadline_note=note,
        funding=fr_public,
        budget=money,
        total_costs=money.total.h,
        total_eu=money.total.m,
        budget_ok=money.within_call,
        budget_msg=money.call_msg,
    )
