"""Preview mode (spec FE5): with no AI connection, agents answer from templates built from the
user's inputs, as in the mockup (fallbackIdeas, kqTemplate, previewReply, templateDoc).
Every result carries a yellow note in the UI.
"""

from app.agents.call_rules import Target
from app.agents.context import KEY_QUESTIONS, chosen_idea
from app.agents.planner import plan
from app.domain.money import euro
from app.domain.trl import effective_trl
from app.domain.workspace import ORG_KIND, Workspace, partner_label, partner_numbers

NOTE = (
    "Preview mode: no AI connection, so this answer is built from your inputs with a template. "
    "Add OPENROUTER_API_KEY in backend/.env for the live agents."
)


def _knowledge(ws: Workspace, target: Target) -> dict:
    pubs = [x for x in ws.pubs.splitlines() if x.strip()]
    return {
        "call": target.title if target.call and not target.call.closed else "no specific call yet",
        "projects": [p.name for p in ws.projects if p.name],
        "pubs": len(pubs),
        "expertise": ws.search.extra.strip(),
        "trl": _trl_label(ws, target),
    }


def _trl_label(ws: Workspace, target: Target) -> str:
    t = effective_trl(ws, target.call)
    if t.source == "none":
        return "not stated by the call"
    span = f"{t.start} → {t.target}" if t.start else f"target {t.target}"
    return span + (" (from the call)" if t.source == "call" else " (your own estimate)")


def chat_reply(ws: Workspace, target: Target, question: str) -> str:
    k = _knowledge(ws, target)
    idea = chosen_idea(ws)
    lines = [
        "Preview mode: I can’t think live here yet, but I’m fed with everything you gave me.",
        f"• Call: {k['call']}",
        f"• Projects: {', '.join(k['projects']) or 'none yet'}",
        f"• Publications: {k['pubs']}",
        f"• Expertise: {k['expertise'] or 'none yet'}",
        f"• TRL: {k['trl']}",
    ]
    if idea:
        lines.append(f"• Idea: {idea.get('title')}")
    lines.append(f"In the live site I’ll use all of this to answer: “{question}”.")
    return "\n".join(lines)


def ideas(ws: Workspace, target: Target) -> dict:
    base = [p for p in ws.projects if p.name] or None
    first = (
        (base[0].name, base[0].results or "existing results")
        if base
        else ("your earlier work", "existing results")
    )  # noqa: E501
    last = (base[-1].name, base[-1].results or "existing results") if base else first
    topic = target.title if target.call else "your call topic"
    exp = (
        ws.search.extra.split(",")[0].strip() if ws.search.extra.strip() else "your core expertise"
    )
    names = ", ".join(p.name for p in base) if base else first[0]
    return {
        "ideas": [
            {
                "title": f"Scaling {first[0]} for {topic}",
                "summary": f"Take the results of {first[0]} from proof of concept to a validated solution for {topic}.",  # noqa: E501
                "builds_on": f"{first[0]}: {first[1]}",
                "beyond": "Moves from single-case results to validation across several sites.",
                "excellence": "Clear, measurable objectives built on proven results.",
                "publications": [
                    f"Validating {exp} at scale: results from multi-site pilots",
                    f"Lessons learned from moving {first[0]} results to practice",
                ],  # noqa: E501
                "citations": [],
            },
            {
                "title": f"Combining {exp} with new data sources",
                "summary": f"Merge {exp} with new data and methods to address a gap in {topic}.",
                "builds_on": names,
                "beyond": "Brings two fields together that are rarely combined.",
                "excellence": "Interdisciplinary method with a novel angle.",
                "publications": [
                    f"A hybrid {exp} approach for {topic}",
                    f"Open dataset and benchmark for {topic}",
                ],  # noqa: E501
                "citations": [],
            },
            {
                "title": f"Open, trustworthy toolkit for {topic}",
                "summary": "Package the consortium’s methods as an open toolkit that others can reuse and test.",  # noqa: E501
                "builds_on": f"{last[0]}: {last[1]}",
                "beyond": "Adds transparency, reproducibility and open-science practices.",
                "excellence": "Strong open science and reusability, valued by evaluators.",
                "publications": [
                    f"An open toolkit for {topic}: design and evaluation",
                    f"Reproducibility in {exp}: a community benchmark",
                ],  # noqa: E501
                "citations": [],
            },
        ]
    }


def _avail(ws: Workspace, target: Target) -> str:
    t = effective_trl(ws, target.call)
    if t.target and t.start:
        return f"Not yet at the level you target: today’s state is around TRL {t.start}, and your project aims for TRL {t.target}. "  # noqa: E501
    if t.target:
        return f"The call expects TRL {t.target} by the end of the project. "
    return "Describe how mature the work is today and what is still missing. "


def key_answers(ws: Workspace, target: Target, keys: list[str]) -> dict:
    k = _knowledge(ws, target)
    idea = chosen_idea(ws)
    countries = list(dict.fromkeys(p.country.strip() for p in ws.partners if p.country.strip()))
    cs = ", ".join(countries) or "several countries"
    scope = target.call.scope[:400] if target.call and target.call.scope else ""
    roles = ", ".join(partner_label(ws.partners, p) for p in ws.partners)
    base = {
        "why": (
            f"The call describes the problem: {scope}"
            if scope
            else "Select a call so I can link your project to the problem it addresses."
        )  # noqa: E501
        + (f" Your idea “{idea.get('title')}” tackles it directly." if idea else ""),
        "eu": f"Yes, if you show it needs cross-border work: your consortium spans {cs}, and the problem, data and users go beyond one country. Argue that no single national programme could fund this scale or mix of expertise.",  # noqa: E501
        "avail": _avail(ws, target)  # noqa: E501
        + (
            f"What is new: {idea.get('beyond')}"
            if idea
            else "Describe what exists and what is still missing."
        ),
        "now": "Make the cost of waiting concrete: if this work doesn’t happen now, Europe falls behind competitors, the policy targets in the call are missed, and the results of your earlier projects "  # noqa: E501
        f"({', '.join(k['projects']) or 'your previous work'}) lose their momentum."
        + (
            f" The call itself closes on {target.call.deadline_text}."
            if target.call and target.call.deadline_text
            else ""
        ),
        "you": f"Your {len(ws.partners)} partners from {cs} cover the core roles: {roles}."
        + (f" You already have results from {', '.join(k['projects'])}." if k["projects"] else ""),
    }
    answers = []
    for key in keys or [x for x, _, _ in KEY_QUESTIONS]:
        own = ws.key_answers.get(key, "").strip()
        answers.append(
            {"key": key, "answer": ("Building on your answer: " if own else "") + base[key]}
        )  # noqa: E501
    return {"answers": answers}


def impact_plan(ws: Workspace, target: Target) -> dict:
    outcomes = []
    if target.call and target.call.expected_outcome:
        for line in target.call.expected_outcome.splitlines():
            line = line.strip("• ").strip()
            if len(line) > 25 and not line.lower().startswith(("project results", "proposals are")):
                outcomes.append({"outcome": line[:300], "result": "", "how": ""})
    if not outcomes:
        outcomes = [
            {"outcome": "Select a call to list its Expected Outcomes.", "result": "", "how": ""}
        ]  # noqa: E501
    return {
        "outcomes": outcomes[:6],
        "lead_users": [{"group": "", "use": "", "involvement": ""}],
        "pathway": [
            {"stage": "output", "description": "", "kpi": "", "target": "", "year": ""},
            {"stage": "outcome", "description": "", "kpi": "", "target": "", "year": ""},
            {"stage": "impact", "description": "", "kpi": "", "target": "", "year": ""},
        ],
        "dec": [
            {"type": t, "measure": "", "audience": "", "channel": "", "kpi": ""}
            for t in ("dissemination", "exploitation", "communication")
        ],
    }


def work_plan(ws: Workspace) -> dict:
    """A template "Draft work plan" answer (the agent's shape): one deliverable per work
    package, effort for its lead, and the usual risks."""
    wps, deliverables, effort = [], [], []
    for i, w in enumerate(ws.wps):
        lead = next((n + 1 for n, p in enumerate(ws.partners) if p.id == w.lead), 1)
        wps.append({"title": w.name, "lead_partner": lead, "start": w.start, "end": w.end,
                    "objectives": f"Deliver the results of {w.name.lower()}.", "tasks": "",
                    "partner_roles": ""})  # fmt: skip
        deliverables.append({"number": f"D{i + 1}.1", "name": f"{w.name} report",
                             "wp": f"WP{i + 1}", "lead": lead, "type": "R",
                             "dissemination": "PU", "due_month": w.end})  # fmt: skip
        effort.append({"wp": f"WP{i + 1}", "partner": lead, "person_months": 6})
    risks = [
        ("Delays at pilot sites", "medium", "high", "Back-up sites and early agreements."),
        (
            "Technical results below target",
            "medium",
            "medium",
            "Stage gates with fallback options.",
        ),
        (
            "Partner drop-out",
            "low",
            "high",
            "Clear roles and a consortium agreement with replacement rules.",
        ),
    ]
    return {
        "work_packages": wps,
        "deliverables": deliverables,
        "milestones": [],
        "risks": [
            {"description": d, "likelihood": lk, "severity": sv, "wps": [], "mitigation": m}
            for d, lk, sv, m in risks
        ],  # fmt: skip
        "effort": effort,
        "subcontracting": [],
        "purchases": [],
        "capacity": "",
        "governance": "Partner 1 coordinates. A steering committee with one representative per partner takes the main decisions; work package leaders report to it.",  # noqa: E501
    }


WHY = {
    "a1": "Staff time for the tasks of {wps}.",
    "b": "A task no partner can do itself; say why, and how the subcontractor was chosen.",
    "c1": "Meetings, pilot visits and conferences; say how many trips and for whom.",
    "c2": "Equipment the project needs; say what is bought and what share the project uses.",
    "c3": "Other goods, works and services; name the main items.",
    "d": "Other cost categories; say which one and why the project needs it.",
}


# typical monthly personnel rates by organisation type, for the template estimate (C81)
PREVIEW_RATES = {"HE": 5500, "RES": 6000, "PUB": 5000, "SME": 5500, "COMP": 7000, "NGO": 4500}


def budget_estimate(ws: Workspace) -> dict:
    return {
        "rates": [
            {"partner": str(i + 1), "monthly_rate": PREVIEW_RATES.get(p.type, 5500),
             "reason": "Template value for this organisation type; check it with the partner."}
            for i, p in enumerate(ws.partners)
        ]
    }  # fmt: skip


def budget_justification(ws: Workspace, items: list) -> dict:
    """A template "Draft budget justification" answer (the agent's shape): one starting text
    per main cost item, to complete by hand."""
    number = partner_numbers(ws.partners)
    return {
        "items": [
            {"partner": number[i.partner], "category": i.category, "wps": i.wps,
             "justification": f"{i.label}: {euro(i.amount)}. "
             + WHY[i.category].format(wps=", ".join(i.wps) or "its work packages")}
            for i in items
        ]
    }  # fmt: skip


def draft(kind: str, ws: Workspace, target: Target) -> dict:
    """A template draft from the inputs (mockup templateDoc), without an Evaluator round."""
    from app.agents.drafting import auto_parts, parts_spec

    call = target.call
    idea = chosen_idea(ws)
    p = plan(ws, call)
    countries = (
        ", ".join(dict.fromkeys(x.country for x in ws.partners if x.country))
        or "your partner countries"
    )  # noqa: E501
    title = (
        idea["title"] if idea else (f"A new project for {target.title}" if call else "Your project")
    )
    wp_lines = [f"- WP{i + 1} {w.name} (M{w.start}–M{w.end})" for i, w in enumerate(ws.wps)]
    roles = [
        f"- {partner_label(ws.partners, x)}: {ORG_KIND.get(x.type, x.type)}" for x in ws.partners
    ]
    budget = f"Duration: {ws.duration} months. Total costs: {euro(p.total_costs)}. Requested EU contribution: {euro(p.total_eu)}."  # noqa: E501
    trl = effective_trl(ws, call)
    reach = (
        (f"from TRL {trl.start} to TRL {trl.target}" if trl.start else f"to TRL {trl.target}")
        if trl.target
        else ""
    )
    objective = (
        f"Advance the solution {reach} within {ws.duration} months, validated with users in {countries}."
        if reach  # noqa: E501
        else f"Deliver the project's results within {ws.duration} months, validated with users in {countries}."
    )  # noqa: E501
    idea_text = (
        f"{idea['summary']} It builds on {idea.get('builds_on', '')}."
        if idea
        else "Generate ideas in 💡 Scientific Excellence/Best Idea to fill this in."
    )  # noqa: E501
    text = {
        "title": [title],
        "objective": [objective],
        "background": [a["answer"] for a in key_answers(ws, target, [])["answers"]],
        "results": [idea_text],
        "phases": wp_lines,
        "organisations": roles,
        "abstract": [title, objective, idea_text, budget],
        "b1": [
            objective,
            idea_text,
            f"Beyond the state of the art: {idea['beyond']}" if idea else "",
        ],  # noqa: E501
        "b2": [
            f"The project contributes to the expected outcomes of “{target.title}”.",
            "Results are validated with users during the project, then taken up by partners and early adopters.",
        ],  # noqa: E501
        "b3": [*wp_lines, *roles, budget],
    }
    text.update(auto_parts(kind, ws, call, target))
    parts = [
        {"key": k, "heading": h, "by": o, "paras": [x for x in text.get(k, []) if x]}
        for k, h, o, _ in parts_spec(kind)
    ]
    return {"kind": kind, "title": title, "parts": parts, "evaluations": [], "status": "preview"}


def assess_idea(ws: Workspace, target: Target, idea_text: str) -> dict:
    """Template assessment of the user's idea (no AI): coverage rows to check by hand."""
    from app.agents.call_brief import heuristic_brief

    brief = heuristic_brief(target.call) if target.call else None
    title = idea_text.strip().split(".")[0][:90] or "Your idea"
    base = ideas(ws, target)["ideas"][0]

    def rows(items: list[str]) -> list[dict]:
        return [{"item": x[:160], "status": "partly",
                 "how": "Check by hand how your idea covers this (no AI connection)."}
                for x in items]  # fmt: skip

    return {
        "restated": idea_text.strip()[:400],
        "exists": "partly",
        "similar_work": [],
        "outcome_coverage": rows(brief.expected_outcomes if brief else []),
        "scope_coverage": rows(brief.scope_items if brief else []),
        "extensions": ["Link every Expected Outcome to a concrete result of your idea.",
                       "Plan validation with the users the call names (pilots, TRL target)."],
        "european_added_value": key_answers(ws, target, ["eu"])["answers"][0]["answer"],
        "regulations": [{"name": r.name, "implication": "Plan compliance from the start."}
                        for r in (brief.regulations if brief else [])],
        "key_answers": key_answers(ws, target, [])["answers"],
        "improved_idea": {**base, "title": title, "summary": idea_text.strip()[:400]},
    }  # fmt: skip
