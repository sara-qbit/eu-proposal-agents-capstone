"""EU Funding for Startups: the "Find matches" Action (ticket 17), its own LangGraph graph.

guard ──▶ rank_calls ──▶ find_organisations ──▶ explain (only when the guard checked) ──▶ END

1. rank_calls: open and forthcoming Portal calls (closed ones never), ranked by the Startup
   Profile with the call embeddings and keyword overlap (the Search Agent's hybrid score).
2. find_organisations: matching CORDIS Projects through OpenAlex filters; their coordinators
   become PM Organisations, ranked by the number of matching projects they coordinated, then by
   the most recent one. Only organisations: no people and no contact data are read or kept.
   The same projects give the typical EU contribution an SME partner received (ticket 19), from
   the CORDIS open data in PostgreSQL (a database read, not an external tool).
3. explain: one structured LLM call writes, per call, why it fits, the role the startup could
   play and the Scope items (word for word from the call) its expertise answers.

Safeguards in code: the profile's free text passes the guard first. When the guard is down
(fails closed) the matches are still ranked, but no LLM text is written. Each external tool
must be on the graph's allowlist and the run may make at most TOOL_BUDGET tool calls.
"""

import logging
import re
from datetime import UTC, datetime
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app.agents.guard import check_message
from app.agents.search import (
    KEYWORD_WEIGHT,
    SEMANTIC_WEIGHT,
    ensure_call_embeddings,
    keyword_overlap,
    query_words,
    semantic_norm,
)
from app.clients.funding_tenders import FundingTendersClient
from app.clients.openalex import CoordinatedProject, OpenAlexClient, keywords
from app.config import get_settings
from app.db import cordis as cordis_db
from app.db import repositories as repo
from app.domain.calls import Call, CallStatus
from app.domain.rules_table import EXAMPLE_CALLS
from app.domain.startups import SmeContribution, StartupProfile, typical_sme_contribution
from app.errors import AppError, ExternalAPIError, UserInputError
from app.graphs.react import merge_usage
from app.llm import Usage, embed_texts, resolve_model, structured_call, track_fallbacks
from app.prompts import data_block, render

log = logging.getLogger(__name__)

TOP_CALLS = 10
TOP_ORGANISATIONS = 10
CORDIS_QUERIES = 3
DISCLAIMER = (
    "Suggestions only: this organisation is not affiliated with this website and has not "
    "asked to be listed."
)

# The graph's tools. Every external request goes through `Tools.take`: a tool not on the
# allowlist is never run, and a run never makes more than TOOL_BUDGET tool calls.
ALLOWED_TOOLS = ("portal_calls", "call_embeddings", "cordis_projects", "institutions")
TOOL_BUDGET = 8

NO_PROFILE = "Save your Startup Profile first: the matches are found from it."
NO_EXPERTISE = "Describe your expertise or give domain keywords in your Startup Profile first."
GUARD_DOWN = (
    "The safety check is unavailable right now, so the matches are ranked without the AI's "
    "explanations (why each call fits, your role and its Scope items). Try again later for them."
)
PREVIEW = "Preview mode: calls are ranked by keywords only, without the AI's explanations."
NO_EXPLANATIONS = "The matches are ranked, but the AI could not explain them this time."
BUDGET_SPENT = "The tool budget of this run is spent, so some sources were not searched."


class MatchedCall(BaseModel):
    id: str
    title: str
    programme: str
    action_type: str = ""
    status: CallStatus
    deadline: str = ""  # ISO date: the page counts down to it
    deadline_text: str = ""
    budget_text: str = ""  # the EU contribution per project
    budget_max: float | None = None
    url: str = ""
    score: int
    why: str = ""
    role: str = ""
    scope_items: list[str] = Field(default_factory=list)


class Evidence(BaseModel):
    """One matching CORDIS Project the organisation coordinated."""

    id: str
    title: str
    year: int | None = None
    scheme: str = ""
    url: str = ""  # the project's public CORDIS page


class PMOrganisation(BaseModel):
    name: str
    country: str = ""
    website: str = ""
    projects: list[Evidence]
    latest_year: int | None = None
    disclaimer: str = DISCLAIMER


class Matches(BaseModel):
    calls: list[MatchedCall]
    organisations: list[PMOrganisation]
    sme_contribution: SmeContribution | None = None  # ticket 19
    notices: list[str] = Field(default_factory=list)
    found_at: str = ""
    model_notice: str = ""


class CallFit(BaseModel):
    call_id: str
    why: str
    role: str
    scope_items: list[str]


class CallFits(BaseModel):
    items: list[CallFit]


class Tools:
    """The run's tool allowlist and budget, enforced in code."""

    def __init__(self, used: int = 0):
        self.used = used
        self.notices: list[str] = []

    def take(self, name: str) -> bool:
        if name not in ALLOWED_TOOLS:
            log.warning("find_matches: rejected tool '%s' (not on the allowlist)", name)
            self.notices.append(f"⛔ Blocked a tool this Action may not use: {name}")
            return False
        if self.used >= TOOL_BUDGET:
            if BUDGET_SPENT not in self.notices:
                self.notices.append(BUDGET_SPENT)
            return False
        self.used += 1
        return True


def _add(a: list | None, b: list | None) -> list:
    return [*(a or []), *(x for x in (b or []) if x not in (a or []))]


class MatchState(TypedDict, total=False):
    profile: StartupProfile
    model: str | None
    user_id: str
    checked: bool  # the guard checked the profile text: the LLM may explain
    tool_calls: int
    candidates: list[Call]
    calls: list[MatchedCall]
    organisations: list[PMOrganisation]
    sme_contribution: SmeContribution
    notices: Annotated[list[str], _add]
    usage: Annotated[dict, merge_usage]


def profile_text(profile: StartupProfile) -> str:
    return "\n".join(x for x in (profile.expertise.strip(), ", ".join(profile.keywords)) if x)


# --- 0. guard ---------------------------------------------------------------------------------


async def guard(state: MatchState) -> dict:
    """The profile's free text reaches the LLM: check it first (fails closed: rank only)."""
    if not get_settings().llm_available:
        return {"checked": False, "notices": [PREVIEW]}
    check = await check_message(profile_text(state["profile"]), state["model"])
    if not check.checked:
        return {"checked": False, "notices": [GUARD_DOWN]}
    await repo.log_usage(None, "guard", resolve_model(state["model"]), check.usage.input_tokens,
                         check.usage.output_tokens, check.usage.cost_usd,
                         user_id=state["user_id"])  # fmt: skip
    return {"checked": True}


# --- 1. calls -----------------------------------------------------------------------------------


async def rank_calls(state: MatchState) -> dict:
    tools = Tools(state.get("tool_calls", 0))
    usage, notices = Usage(), []
    calls: list[Call] = []
    fallback = True
    if tools.take("portal_calls"):
        try:
            calls = await FundingTendersClient().current_calls()
            await repo.upsert_calls(calls)
            fallback = False
        except ExternalAPIError as exc:
            notices.append(exc.user_message)
    if fallback:
        calls = [c.model_copy(deep=True) for c in EXAMPLE_CALLS]
    calls = [c for c in calls if not c.closed]  # only calls a startup can still join

    text = profile_text(state["profile"])
    words = query_words(text)
    similarities: dict[str, float] = {}
    if get_settings().llm_available and not fallback and tools.take("call_embeddings"):
        try:
            usage.add(await ensure_call_embeddings(calls))
            [vector], u = await embed_texts([text])
            usage.add(u)
            similarities = await repo.call_similarities([c.id for c in calls], vector)
        except AppError as exc:
            notices.append(exc.user_message)
    ranked = []
    for call in calls:
        kw, _ = keyword_overlap(words, call)
        if similarities:
            sem = semantic_norm(similarities.get(call.id, 0.0))
            score = round(100 * (SEMANTIC_WEIGHT * sem + KEYWORD_WEIGHT * kw))
        else:
            score = round(100 * kw)
        ranked.append((score, call))
    ranked.sort(key=lambda sc: (sc[0], -(sc[1].deadline.toordinal() if sc[1].deadline else 0)),
                reverse=True)  # fmt: skip
    top = [(s, c) for s, c in ranked if s > 0][:TOP_CALLS]
    return {
        "candidates": [c for _, c in top],
        "calls": [matched(c, s) for s, c in top],
        "tool_calls": tools.used,
        "notices": notices + tools.notices,
        "usage": usage.model_dump(),
    }


def matched(call: Call, score: int) -> MatchedCall:
    return MatchedCall(
        id=call.id, title=call.title, programme=call.programme, action_type=call.action_type,
        status=call.status, deadline=call.deadline.isoformat() if call.deadline else "",
        deadline_text=call.deadline_text, budget_text=call.budget_text,
        budget_max=call.budget_max, url=call.url, score=score,
    )  # fmt: skip


# --- 2. PM Organisations ----------------------------------------------------------------------


# Single-beneficiary grants (fellowships, ERC, EIC Accelerator) have no consortium to join.
_SINGLE_BENEFICIARY = re.compile(r"MSCA|ERC|EIC-ACC|SME-?INST", re.IGNORECASE)


def cordis_queries(profile: StartupProfile) -> list[str]:
    """Up to CORDIS_QUERIES short queries: each domain keyword, then the expertise's keywords."""
    queries = [*profile.keywords, keywords(profile.expertise, 4)]
    return [q for q in dict.fromkeys(q.strip() for q in queries) if q][:CORDIS_QUERIES]


def consortium_projects(projects: list[CoordinatedProject]) -> list[CoordinatedProject]:
    """The matching projects a partner can join: each once, single-beneficiary grants left out."""
    unique = {p.id: p for p in projects}.values()
    return [p for p in unique if not _SINGLE_BENEFICIARY.search(p.scheme)]


def rank_organisations(projects: list[CoordinatedProject]) -> list[PMOrganisation]:
    """Coordinators of matching consortium projects, by number of projects, then by the most
    recent one; each with its projects as evidence (newest first)."""
    by_org: dict[str, list[CoordinatedProject]] = {}
    for p in consortium_projects(projects):
        if p.coordinator:
            by_org.setdefault(p.coordinator_id or p.coordinator.lower(), []).append(p)
    orgs = []
    for group in by_org.values():
        group.sort(key=lambda p: p.year or 0, reverse=True)
        orgs.append(PMOrganisation(
            name=group[0].coordinator, country=group[0].country, latest_year=group[0].year,
            projects=[Evidence(id=p.id, title=p.title, year=p.year, scheme=p.scheme, url=p.url)
                      for p in group],
        ))  # fmt: skip
    orgs.sort(key=lambda o: (-len(o.projects), -(o.latest_year or 0), o.name))
    return orgs[:TOP_ORGANISATIONS]


async def find_organisations(state: MatchState) -> dict:
    tools = Tools(state.get("tool_calls", 0))
    client = OpenAlexClient()
    projects: list[CoordinatedProject] = []
    notices = []
    try:
        for query in cordis_queries(state["profile"]):
            if not tools.take("cordis_projects"):
                break
            projects += await client.coordinated_projects(query)
        orgs = rank_organisations(projects)
        ids = {p.coordinator: p.coordinator_id for p in projects if p.coordinator_id}
        wanted = [ids[o.name] for o in orgs if o.name in ids]
        if wanted and tools.take("institutions"):
            sites = await client.homepages(wanted)
            for org in orgs:
                org.website = sites.get(ids.get(org.name, ""), "")
    except ExternalAPIError as exc:
        notices.append(exc.user_message)
        orgs = rank_organisations(projects)
    return {
        "organisations": orgs,
        "sme_contribution": await sme_contribution(projects),
        "tool_calls": tools.used,
        "notices": notices + tools.notices,
    }


async def sme_contribution(projects: list[CoordinatedProject]) -> SmeContribution:
    """The typical EU contribution an SME partner received in the matching consortium
    projects (CORDIS open data; OpenAlex gives only each project's total)."""
    ids = [p.id for p in consortium_projects(projects)]
    loaded = await cordis_db.participant_count() > 0
    by_project = await cordis_db.sme_contributions(ids) if loaded and ids else {}
    return typical_sme_contribution(by_project, len(ids), data_loaded=loaded)


# --- 3. explain -------------------------------------------------------------------------------

_EMAIL = re.compile(r"(mailto:)?[\w.+-]+@[\w-]+(\.[\w-]+)+")
_PHONE = re.compile(r"\+\d[\d\s().-]{6,}\d")


def without_contacts(text: str) -> str:
    """No contact data in the output, whatever the model wrote."""
    text = _PHONE.sub("", _EMAIL.sub("", text))
    return re.sub(r"\s+([.,;:])", r"\1", re.sub(r"\s{2,}", " ", text)).strip()


def _plain(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower().rstrip(".;:")


def quoted_items(items: list[str], call: Call) -> list[str]:
    """Only items copied from the call's Scope or Expected Outcome (grounding): at most 3."""
    source = _plain(f"{call.expected_outcome} {call.scope}")
    kept = [i.strip()[:300] for i in items if i.strip() and _plain(i) in source]
    return list(dict.fromkeys(kept))[:3]


async def explain(state: MatchState) -> dict:
    calls, candidates = state.get("calls") or [], {c.id: c for c in state.get("candidates") or []}
    if not calls:
        return {}
    profile = state["profile"]
    text = "\n\n".join(
        f"call_id: {c.id}\nTitle: {c.title}\n"
        f"Expected Outcome: {candidates[c.id].expected_outcome[:1500]}\n"
        f"Scope: {candidates[c.id].scope[:1500]}"
        for c in calls
    )
    roles = ", ".join(profile.roles) or "not given"
    about = f"{profile_text(profile)}\nPossible roles: {roles}\nTRL: {profile.trl or 'not given'}"
    try:
        result, usage = await structured_call(
            CallFits, render("startup_matches"),
            data_block("Startup Profile", about) + "\n\n" + data_block("calls", text),
            model_key=state["model"],
        )  # fmt: skip
    except AppError as exc:  # the ranking stands; only the explanations are missing
        log.warning("find_matches: no explanations: %s", exc.detail or exc.user_message)
        return {"notices": [f"{NO_EXPLANATIONS} {exc.user_message}"]}
    by_id = {item.call_id: item for item in result.items}
    out = []
    for call in calls:
        fit = by_id.get(call.id)
        if fit is not None:
            call = call.model_copy(update={
                "why": without_contacts(fit.why)[:600],
                "role": without_contacts(fit.role)[:300],
                "scope_items": quoted_items(fit.scope_items, candidates[call.id]),
            })  # fmt: skip
        out.append(call)
    return {"calls": out, "usage": usage.model_dump()}


def _explain_or_end(state: MatchState) -> str:
    return "explain" if state.get("checked") else END


_graph = None


def graph():
    """Compile the Find matches graph once (no checkpointer: it never pauses)."""
    global _graph
    if _graph is None:
        g = StateGraph(MatchState)
        g.add_node("guard", guard)
        g.add_node("rank_calls", rank_calls)
        g.add_node("find_organisations", find_organisations)
        g.add_node("explain", explain)
        g.add_edge(START, "guard")
        g.add_edge("guard", "rank_calls")
        g.add_edge("rank_calls", "find_organisations")
        g.add_conditional_edges("find_organisations", _explain_or_end)
        g.add_edge("explain", END)
        _graph = g.compile(name="find_matches")
    return _graph


async def find_matches(profile: StartupProfile | None, user_id: str, model: str | None) -> Matches:
    """Run the Action for a saved Startup Profile (refused before any cost when it is empty)."""
    if profile is None:
        raise UserInputError(NO_PROFILE)
    if not profile_text(profile):
        raise UserInputError(NO_EXPERTISE, field="expertise")
    limit = get_settings().actions_per_hour
    if await repo.user_actions_last_hour(user_id, "find_matches") >= limit:
        raise UserInputError(
            f"You reached the limit of {limit} match searches per hour. "
            "Please wait a little and try again."
        )
    with track_fallbacks() as fallbacks:
        state = await graph().ainvoke(
            {"profile": profile, "model": model, "user_id": user_id, "tool_calls": 0,
             "notices": []}
        )  # fmt: skip
    usage = Usage(**{k: state.get("usage", {}).get(k, 0) for k in Usage.model_fields})
    await repo.log_usage(None, "find_matches", fallbacks.answered_by(model), usage.input_tokens,
                         usage.output_tokens, usage.cost_usd, user_id=user_id)  # fmt: skip
    return Matches(
        calls=state.get("calls") or [],
        organisations=state.get("organisations") or [],
        sme_contribution=state.get("sme_contribution"),
        notices=state.get("notices") or [],
        found_at=datetime.now(UTC).isoformat(timespec="seconds"),
        model_notice=fallbacks.notice,
    )
