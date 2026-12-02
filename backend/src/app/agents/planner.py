"""Planner 🗺️: rule-based (spec § 5.4). Work plan tips, Preparation countdown and Funding Rules.

Texts and rules are ported word for word from the mockup's renderVals().
"""

import re
from datetime import date, timedelta

from pydantic import BaseModel

from app.domain.agent_data import IMPACT_REPAIRED, WpDetail, read_agent_data
from app.domain.calls import Call
from app.domain.trl import ANNEX_B, effective_trl
from app.domain.workspace import ORG_KIND, Workspace, partner_label

NONPROFIT = {"HE", "RES", "PUB", "NGO"}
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
HE_INDIRECT = {
    "indirect": 25,
    "indirectHeadline": "25%",
    "indirectText": "Flat rate on eligible direct costs. Not applied to subcontracting or financial support to third parties.",  # noqa: E501
}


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
    budget_rows: list[dict]
    total_costs: float
    total_eu: float
    budget_ok: bool
    budget_msg: str
    trl: dict = {}  # v1.6: where the TRL comes from (call / user / none)


def fmt(d: date) -> str:
    return f"{d.day} {MON[d.month - 1]} {d.year}"


def euro(n: float) -> str:
    return "€" + f"{round(n):,}"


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


def work_plan_detail_checks(ws: Workspace, personnel_eur: float) -> list[str]:
    """Checks on the 🗓️ Management and Implementation details (deliverables, effort...)."""
    plan_data, problem = read_agent_data("work_plan", ws.agent_data.get("work_plan") or None)
    if problem:
        return [UNREADABLE.format(part="Management and Implementation", problem=problem)]
    if plan_data is None or not plan_data.details:
        return []
    details: dict[str, WpDetail] = plan_data.details
    tips = []
    ids = [p.id for p in ws.partners]
    effort_total: dict[int, float] = {}
    for i, w in enumerate(ws.wps):
        code = f"WP{i + 1}"
        d = details.get(code) or WpDetail()
        if not d.deliverables:
            tips.append(f"{code} has no deliverable yet. Every work package needs at least one.")
        months = [x.month for x in d.deliverables + d.milestones]
        if any(m < 1 or m > ws.duration for m in months):
            tips.append(
                f"{code}: some deliverables or milestones fall outside the {ws.duration} months."
            )
        effort = {int(k): v for k, v in d.effort.items() if k.isdigit()}
        for num, pm in effort.items():
            if 1 <= num <= len(ids):
                effort_total[ids[num - 1]] = effort_total.get(ids[num - 1], 0) + pm
        lead_num = ids.index(w.lead) + 1 if w.lead in ids else 0
        if lead_num and effort.get(lead_num, 0) <= 0:
            tips.append(f"The leader of {code} has no person-months in it.")
    idle = [partner_label(ws.partners, p) for p in ws.partners if effort_total.get(p.id, 0) <= 0]
    if idle:
        tips.append(", ".join(idle) + " has no effort (person-months) in any work package.")
    months_total = sum(effort_total.values())
    if months_total and personnel_eur:
        per_month = personnel_eur / months_total
        if per_month < 3000 or per_month > 15000:
            tips.append(
                f"Check the effort against the budget: {months_total:g} person-months for "
                f"{euro(personnel_eur)} of personnel costs is {euro(per_month)} per person-month."
            )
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


def funding_for(call: Call | None, target_id: str) -> dict:
    prog = call.programme if call else "HORIZON"
    action = call.action_type if call else target_id.removeprefix("gen-")
    if call and call.closed:
        return {
            "closed": True,
            "rateHeadline": "—",
            "rateText": "Horizon 2020 used 100% for RIA/CSA and 70% (100% non-profit) for IA.",
            "indirectHeadline": "25%",
            "indirectText": "Horizon 2020 also used a 25% flat rate.",
            "note": "",
        }
    if prog == "DIGITAL":
        return {
            "rate": {"all": 50},
            "rateHeadline": "50%",
            "rateText": "Example for a Digital Europe Simple Grant. Other Digital Europe action types use other rates, such as 100% for coordination and support actions.",  # noqa: E501
            "indirect": 7,
            "indirectHeadline": "7%",
            "indirectText": "Flat rate on eligible direct costs in this example, not on subcontracting.",  # noqa: E501
            "note": "Digital Europe has its own funding rules, different from Horizon Europe. Check the call document.",  # noqa: E501
        }
    if prog == "CEF":
        return {
            "rate": {"all": 50},
            "rateHeadline": "up to 50%",
            "rateText": "Example rate. CEF rates depend on the sector and the kind of project, and are set in each call.",  # noqa: E501
            "indirect": 7,
            "indirectHeadline": "7%",
            "indirectText": "Example flat rate; check what your CEF call allows.",
            "note": "CEF has its own funding rules, different from Horizon Europe. Check the call document.",  # noqa: E501
        }
    if action == "IA":
        return {
            "rate": {"nonprofit": 100, "forprofit": 70},
            "rateHeadline": "70% · 100%",
            "rateText": "70% for companies and other for-profit organisations, 100% for non-profit ones such as universities and research organisations.",  # noqa: E501
            "note": "",
            **HE_INDIRECT,
        }
    return {
        "rate": {"all": 100},
        "rateHeadline": "100%",
        "rateText": "Of eligible costs, for every type of organisation.",
        "note": "",
        **HE_INDIRECT,
    }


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
    rows, tot_cost, tot_eu = [], 0.0, 0.0
    if not fr.get("closed"):
        for i, p in enumerate(ws.partners):
            c = ws.costs.get(str(p.id))
            personnel, other, sub = (c.personnel, c.other, c.sub) if c else (0, 0, 0)
            direct = personnel + other + sub
            indirect = (personnel + other) * fr["indirect"] / 100
            total = direct + indirect
            rate_map = fr["rate"]
            if "all" in rate_map:
                rate = rate_map["all"]
            else:
                rate = rate_map["nonprofit" if p.type in NONPROFIT else "forprofit"]
            eu = total * rate / 100
            tot_cost += total
            tot_eu += eu
            kind = ORG_KIND.get(p.type, "") + (
                " · non-profit" if p.type in NONPROFIT else " · for-profit"
            )
            rows.append(
                {
                    "id": p.id,
                    "label": partner_label(ws.partners, p) if i >= 0 else "",
                    "kind": kind,
                    "rate": rate,
                    "personnel": personnel,
                    "other": other,
                    "sub": sub,
                    "indirectFmt": euro(indirect),
                    "totalFmt": euro(total),
                    "euFmt": euro(eu),
                }
            )
    cap = call.budget_max if call and call.budget_max else 0
    over = bool(cap) and tot_eu > cap
    budget = call.budget_text if call else ""
    if cap:
        msg = (
            f"Your EU contribution ({euro(tot_eu)}) is above this call’s {budget} per project. "
            "Reduce costs or check the topic text."
            if over
            else f"Your EU contribution fits this call’s {budget} per project."
        )
    else:
        msg = "Pick a specific call to compare with its budget per project."
    fr_public = {k: v for k, v in fr.items() if k != "rate"}
    personnel = sum(c.personnel for c in ws.costs.values())
    t = effective_trl(ws, call)
    trl = {**t.model_dump(), "annex_b": {str(k): v for k, v in ANNEX_B.items()}}
    return PlannerOutput(
        trl=trl,
        tips=work_plan_tips(ws) + work_plan_detail_checks(ws, personnel),
        impact_tips=impact_checks(ws),
        steps=steps,
        prep_done=done_count,
        prep_total=len(steps),
        prep_hint=hint,
        deadline_iso=deadline.isoformat() if deadline else "",
        days_left_label=days_label,
        deadline_note=note,
        funding=fr_public,
        budget_rows=rows,
        total_costs=tot_cost,
        total_eu=tot_eu,
        budget_ok=not over,
        budget_msg=msg,
    )
