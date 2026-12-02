"""The 'always fed' context block for SEA and PM (spec § 5.2), built from the Workspace."""

from collections.abc import Iterator
from contextlib import contextmanager, suppress
from contextvars import ContextVar

from pydantic import BaseModel

from app.agents.call_rules import Target
from app.domain.calls import Call
from app.domain.trl import effective_trl
from app.domain.workspace import ORG_KIND, Workspace, partner_label

KEY_QUESTIONS = [
    ("why", "Why bother?", "What problem are you trying to solve?"),
    ("eu", "Is it a European priority?", "Could it be solved at national level?"),
    ("avail", "Is the solution already available?", "Product, service, technology transfer"),
    ("now", "Why now?", "What would happen if this research was not completed now?"),
    ("you", "Why you?", "Do you have the best consortium to do this work?"),
]
TECH_FIELDS = {
    "Computer Science",
    "Engineering",
    "Mathematics",
    "Physics and Astronomy",
    "Materials Science",
    "Energy",
}


class AgentContext(BaseModel):
    """Everything an agent run needs, passed to tools through the graph config."""

    workspace_id: str
    model: str | None = None
    target: Target
    context_text: str
    query_text: str  # short text for literature / project searches
    use_arxiv: bool = False
    partner_countries: list[str] = []
    # The guard could not check the user's message: the run gets no tools at all.
    restricted: bool = False


# The run's context belongs to one request: graph nodes and tools run in tasks that copy
# this variable, so concurrent runs never see each other's (and it is not JSON for the
# checkpointer, so it cannot live in graph state).
_RUN_CTX: ContextVar[AgentContext] = ContextVar("agent_context")


@contextmanager
def agent_context(ctx: AgentContext) -> Iterator[None]:
    """Make `ctx` the current run's context; it is removed again when the block ends."""
    token = _RUN_CTX.set(ctx)
    try:
        yield
    finally:
        with suppress(ValueError):  # closed from another context (e.g. a GC'd generator)
            _RUN_CTX.reset(token)


def current_ctx() -> AgentContext:
    """The context of the run in progress; LookupError outside a run."""
    return _RUN_CTX.get()


def arxiv_gate(call: Call | None, topic_field: str = "") -> bool:
    """Deterministic rule: technical / engineering calls also use arXiv (decision 6)."""
    if call is None:
        return topic_field in TECH_FIELDS
    if call.programme == "DIGITAL":
        return True
    if call.programme == "CEF" and "DIGITAL" in call.id.upper():
        return True
    if call.programme == "HORIZON" and call.cluster in {"4", "5"}:
        return True
    return topic_field in TECH_FIELDS


def ideas_of(ws: Workspace) -> list[dict]:
    return list(ws.agent_data.get("ideas") or [])


def chosen_idea(ws: Workspace) -> dict | None:
    ideas = ideas_of(ws)
    focus = ws.agent_data.get("focus_idea")
    if isinstance(focus, int) and 0 <= focus < len(ideas):
        return ideas[focus]
    return ideas[0] if ideas else None


def _rows(items: object) -> list[dict]:
    """Table rows as dicts; anything else (None, empty, malformed) is skipped."""
    return [r for r in items if isinstance(r, dict)] if isinstance(items, list) else []


def build_context(ws: Workspace, target: Target, memories: list[str]) -> str:
    call = target.call
    lines = [f"Call: {target.title} ({target.meta})."]
    if call:
        if call.expected_outcome:
            lines.append(f"Expected Outcome: {call.expected_outcome[:3000]}")
        if call.scope:
            lines.append(f"Scope: {call.scope[:3000]}")
        if call.budget_text:
            lines.append(f"Budget per project: {call.budget_text}.")
    lines.append("Call conditions: " + " ".join(target.rules.text))
    lines.append("Team expertise: " + (ws.search.extra.strip() or "not given"))
    if ws.search.query.strip():
        lines.append("Project idea: " + ws.search.query.strip())
    lines.append(effective_trl(ws, call).text())
    projects = "; ".join(f"{p.name} ({p.results or 'no details'})" for p in ws.projects if p.name)
    lines.append("Funded Projects whose results we can reuse: " + (projects or "none given"))
    pubs = "; ".join(x.strip() for x in ws.pubs.splitlines() if x.strip())
    lines.append("Publications: " + (pubs or "none given"))
    answered = [
        f"{q} {ws.key_answers[k].strip()}"
        for k, q, _ in KEY_QUESTIONS
        if ws.key_answers.get(k, "").strip()
    ]
    if answered:
        lines.append("Partners' answers to the key questions: " + " | ".join(answered))
    idea = chosen_idea(ws)
    if idea:
        lines.append(f"Chosen idea: {idea.get('title')} — {idea.get('summary')}")
    consortium = ", ".join(
        f"{partner_label(ws.partners, p)} [{ORG_KIND.get(p.type, p.type)}, {p.status}]"
        for p in ws.partners
    )
    lines.append("Consortium: " + (consortium or "no partners yet"))
    wps = "; ".join(
        f"WP{i + 1} {w.name} M{w.start}-M{w.end}" for i, w in enumerate(ws.wps) if w.name
    )
    lines.append(f"Duration: {ws.duration} months. Work packages: {wps or 'none'}")
    impact = ws.agent_data.get("impact_plan")
    if impact:  # rows can be empty or half-filled in the editable tables: skip, never crash
        links = "; ".join(
            f"{o.get('outcome', '')} -> {o.get('result', '')}"
            for o in _rows(impact.get("outcomes"))
            if o.get("outcome") or o.get("result")
        )
        users = "; ".join(u["group"] for u in _rows(impact.get("lead_users")) if u.get("group"))
        kpis = "; ".join(
            f"{s['kpi']}: {s.get('target', '?')} by {s.get('year', '?')}"
            for s in _rows(impact.get("pathway"))
            if s.get("kpi")
        )
        lines.append(
            f"Impact plan: outcomes -> results: {links}. Lead Users: {users}. KPIs: {kpis}"
        )
    work_plan = ws.agent_data.get("work_plan")
    if work_plan:
        dels = "; ".join(
            f"{code}: "
            + ", ".join(
                f"{d.get('code', '')} {d['title']} (M{d.get('month', '?')})"
                for d in _rows(w.get("deliverables"))
                if d.get("title")
            )
            for code, w in (work_plan.get("details") or {}).items()
            if isinstance(w, dict)
        )
        risks = "; ".join(
            f"{r['risk']} -> {r.get('mitigation', '')}"
            for r in _rows(work_plan.get("risks"))
            if r.get("risk")
        )
        lines.append(
            f"Deliverables: {dels}. Risks: {risks}. Governance: {work_plan.get('governance', '')}"
        )
    if memories:
        lines.append("Remembered facts and preferences: " + " | ".join(memories))
    return "\n".join(lines)


def query_text(ws: Workspace, target: Target) -> str:
    """A short search query for literature and projects."""
    idea = chosen_idea(ws)
    parts = [target.title if target.call else "", ws.search.query, ws.search.extra]
    if idea:
        parts.insert(0, str(idea.get("title", "")))
    text = " ".join(p for p in parts if p).strip()
    return text[:200] or "European research and innovation project"
