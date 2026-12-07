"""EU Funding for Startups: the "Draft outreach" Action (ticket 18), its own LangGraph graph.

guard ──▶ draft ──▶ END

For one of the saved matching calls (ticket 17) and up to MAX_ORGANISATIONS of the saved PM
Organisations, one structured LLM call drafts a pitch email per organisation and a one-page
Capability Statement from the Startup Profile. The startup copies and sends them itself: the
page is discovery only, with no in-app messaging.

Grounding in code: the call and the facts (country, team size, founding year, TRL, SME status,
past grants) come from the saved profile and matches, not from the model; an email that does not
name the call gets a "Re:" line that does; contact data the model wrote is removed; emails for
organisations the startup did not tick are dropped. The Action uses no tools.
"""

import logging
from datetime import UTC, datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from app.agents.guard import check_message
from app.agents.startup_matches import (
    MatchedCall,
    Matches,
    PMOrganisation,
    profile_text,
    without_contacts,
)
from app.config import get_settings
from app.db import repositories as repo
from app.domain.startups import (
    ROLE_LABELS,
    TIME_LABELS,
    StartupProfile,
    country_status,
    sme_status,
)
from app.errors import ExternalAPIError, UserInputError
from app.llm import Usage, resolve_model, structured_call, track_fallbacks
from app.prompts import data_block, render

log = logging.getLogger(__name__)

MAX_ORGANISATIONS = 5
SME_FACT = {
    "micro": "SME status: micro enterprise (EU SME definition)",
    "small": "SME status: small enterprise (EU SME definition)",
    "medium": "SME status: medium-sized enterprise (EU SME definition)",
    "not_sme": "SME status: not an SME (EU SME definition)",
}
STATUS_TEXT = {"MS": "EU Member State", "AC": "Associated Country", "OTHER": ""}

NO_PROFILE = "Save your Startup Profile first: the outreach is drafted from it."
NO_MATCHES = "Find matches first: the outreach is drafted for one of your matching calls."
UNKNOWN_CALL = "Choose one of your matching calls. Find matches again if the list changed."
NO_ORGANISATIONS = f"Tick between 1 and {MAX_ORGANISATIONS} PM Organisations to write to."
UNKNOWN_ORGANISATION = (
    "Tick PM Organisations from your matches. Find matches again if the list changed."
)
NO_AI = "Outreach drafts are written by the AI model, which is not connected (preview mode)."
GUARD_DOWN = (
    "The safety check is unavailable right now, so the outreach cannot be drafted. Try again later."
)
MISSING_EMAIL = "No email was drafted for {name} this time. Draft outreach again to get one."


class StatementText(BaseModel):
    """What the model writes for the Capability Statement."""

    headline: str
    summary: str
    capabilities: list[str]
    role: str
    track_record: str
    why_this_call: str


class EmailText(BaseModel):
    organisation: str
    subject: str
    body: str


class OutreachDraft(BaseModel):
    """The model's structured answer."""

    statement: StatementText
    emails: list[EmailText]


class CapabilityStatement(StatementText):
    call: str  # "<title> (<id>)", from the saved match
    key_facts: list[str]  # from the profile, never from the model
    text: str = ""  # the whole statement as plain text, ready to copy


class PitchEmail(EmailText):
    text: str = ""  # "Subject: ..." and the body, ready to copy


class Outreach(BaseModel):
    call_id: str
    call_title: str
    statement: CapabilityStatement
    emails: list[PitchEmail]
    notices: list[str] = Field(default_factory=list)
    drafted_at: str = ""
    model_notice: str = ""


class OutreachState(TypedDict, total=False):
    profile: StartupProfile
    call: MatchedCall
    organisations: list[PMOrganisation]
    model: str | None
    user_id: str
    draft: OutreachDraft
    usage: dict


# --- facts from the profile ---------------------------------------------------------------------


def key_facts(profile: StartupProfile) -> list[str]:
    facts = []
    if profile.country:
        c = country_status(profile.country)
        status = ", ".join(x for x in (STATUS_TEXT[c.status], c.widening and "Widening country")
                           if x)  # fmt: skip
        facts.append(f"Country: {c.country}" + (f" ({status})" if status else ""))
    if profile.team_size:
        people = "person" if profile.team_size == 1 else "people"
        facts.append(f"Team size: {profile.team_size} {people}")
    if profile.founded:
        facts.append(f"Founded: {profile.founded}")
    if profile.trl:
        facts.append(f"Technology readiness: TRL {profile.trl}")
    sme = sme_status(profile.team_size, profile.turnover, profile.balance_sheet)
    if sme.size in SME_FACT:
        facts.append(SME_FACT[sme.size])
    if profile.roles:
        facts.append("Roles: " + ", ".join(ROLE_LABELS[r] for r in profile.roles))
    if profile.available_time:
        facts.append(f"Time for a project: {TIME_LABELS[profile.available_time]}")
    if profile.past_grants.strip():
        facts.append(f"Past grants: {profile.past_grants.strip()}")
    return facts


def call_name(call: MatchedCall) -> str:
    return f"{call.title} ({call.id})"


# --- the graph ------------------------------------------------------------------------------------


async def guard(state: OutreachState) -> dict:
    """The profile's free text reaches the LLM: check it first. Everything this Action writes
    comes from the model, so a guard that cannot judge stops the run (fails closed)."""
    profile = state["profile"]
    text = "\n".join(x for x in (profile.name, profile_text(profile), profile.past_grants) if x)
    check = await check_message(text, state["model"])
    if not check.checked:
        raise ExternalAPIError("guard", GUARD_DOWN)
    await repo.log_usage(None, "guard", resolve_model(state["model"]), check.usage.input_tokens,
                         check.usage.output_tokens, check.usage.cost_usd,
                         user_id=state["user_id"])  # fmt: skip
    return {}


async def draft(state: OutreachState) -> dict:
    profile, call = state["profile"], state["call"]
    roles = ", ".join(ROLE_LABELS[r] for r in profile.roles) or "not given"
    about = (
        f"Startup name: {profile.name or 'not given'}\n"
        f"{profile_text(profile)}\nPossible roles: {roles}\n" + "\n".join(key_facts(profile))
    )
    call_text = (
        f"call_id: {call.id}\nTitle: {call.title}\nProgramme: {call.programme} {call.action_type}\n"
        f"Deadline: {call.deadline_text or call.deadline or 'not given'}\n"
        f"Why it fits: {call.why}\nRole the startup could play: {call.role}\n"
        "Scope items the startup answers:\n" + "\n".join(f"- {i}" for i in call.scope_items)
    )
    orgs_text = "\n\n".join(
        f"organisation: {o.name}\nCountry: {o.country or 'not given'}\nMatching CORDIS Projects it "
        "coordinated: " + "; ".join(f"{p.title} ({p.year or 'year not given'})" for p in o.projects)
        for o in state["organisations"]
    )
    result, usage = await structured_call(
        OutreachDraft, render("startup_outreach"),
        data_block("Startup Profile", about) + "\n\n" + data_block("call", call_text) + "\n\n"
        + data_block("PM Organisations", orgs_text),
        model_key=state["model"],
    )  # fmt: skip
    return {"draft": result, "usage": usage.model_dump()}


_graph = None


def graph():
    """Compile the Draft outreach graph once (no checkpointer: it never pauses)."""
    global _graph
    if _graph is None:
        g = StateGraph(OutreachState)
        g.add_node("guard", guard)
        g.add_node("draft", draft)
        g.add_edge(START, "guard")
        g.add_edge("guard", "draft")
        g.add_edge("draft", END)
        _graph = g.compile(name="draft_outreach")
    return _graph


# --- grounding the answer -----------------------------------------------------------------------


def _clean(text: str, limit: int) -> str:
    """No contact data, at most `limit` characters (cut at a word); paragraphs are kept."""
    text = "\n".join(without_contacts(line) for line in text.strip().splitlines()).strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def role_label(role: str, profile: StartupProfile) -> str:
    """The role label the statement's role starts with; else the startup's first role, if any."""
    known = [label for label in ROLE_LABELS.values() if role.lower().startswith(label.lower())]
    return known[0] if known else (ROLE_LABELS[profile.roles[0]] if profile.roles else "")


def ground_email(email: EmailText, name: str, call: MatchedCall, role: str) -> PitchEmail:
    """Every email names the call by its ID and the startup's role: a "Re:" line adds what the
    model left out."""
    subject, body = _clean(email.subject, 200), _clean(email.body, 3000)
    missing = [] if call.id.lower() in body.lower() else [call_name(call)]
    if role and role.lower() not in body.lower():
        missing.append(f"Our role: {role}")
    if missing:
        body = f"Re: {' · '.join(missing)}\n\n{body}"
    return PitchEmail(organisation=name, subject=subject, body=body,
                      text=f"Subject: {subject}\n\n{body}")  # fmt: skip


def ground_statement(
    text: StatementText, profile: StartupProfile, call: MatchedCall
) -> CapabilityStatement:
    s = StatementText(
        headline=_clean(text.headline, 200),
        summary=_clean(text.summary, 800),
        capabilities=[c for c in (_clean(c, 200) for c in text.capabilities[:6]) if c],
        role=_clean(text.role, 400) or call.role,
        track_record=_clean(text.track_record, 600),
        why_this_call=_clean(text.why_this_call, 800),
    )
    label = role_label(s.role, profile)
    if label and not s.role.lower().startswith(label.lower()):
        s.role = f"{label}: {s.role}"
    facts = key_facts(profile)
    parts = [
        s.headline, f"Capability Statement for the call {call_name(call)}", s.summary,
        "Core capabilities:\n" + "\n".join(f"- {c}" for c in s.capabilities),
        f"Our role in the project: {s.role}",
        f"Why this call: {s.why_this_call}",
        f"Track record: {s.track_record}" if s.track_record else "",
        "Key facts:\n" + "\n".join(f"- {f}" for f in facts),
    ]  # fmt: skip
    return CapabilityStatement(**s.model_dump(), call=call_name(call), key_facts=facts,
                               text="\n\n".join(p for p in parts if p))  # fmt: skip


def _name_key(name: str) -> str:
    return " ".join(name.lower().split())


def email_for(name: str, emails: list[EmailText]) -> EmailText | None:
    """The model's email for an organisation: its name as given, or with something added
    ("Tecnalia (Spain)")."""
    key = _name_key(name)
    exact = [e for e in emails if _name_key(e.organisation) == key]
    close = [e for e in emails if _name_key(e.organisation).startswith(key)]
    return (exact or close or [None])[0]


# --- the Action -----------------------------------------------------------------------------------


def chosen(
    matches: dict | None, call_id: str, names: list[str]
) -> tuple[MatchedCall, list[PMOrganisation]]:
    """The saved matching call and PM Organisations the startup chose (refused otherwise)."""
    if not matches:
        raise UserInputError(NO_MATCHES)
    saved = Matches.model_validate(matches)
    call = next((c for c in saved.calls if c.id == call_id), None)
    if call is None:
        raise UserInputError(UNKNOWN_CALL, field="call_id")
    names = list(dict.fromkeys(names))
    if not 1 <= len(names) <= MAX_ORGANISATIONS:
        raise UserInputError(NO_ORGANISATIONS, field="organisations")
    by_name = {o.name: o for o in saved.organisations}
    if any(n not in by_name for n in names):
        raise UserInputError(UNKNOWN_ORGANISATION, field="organisations")
    return call, [by_name[n] for n in names]


async def draft_outreach(
    profile: StartupProfile | None,
    matches: dict | None,
    call_id: str,
    names: list[str],
    user_id: str,
    model: str | None,
) -> Outreach:
    """Run the Action (refused before any cost when the profile, call or choices are wrong)."""
    if profile is None:
        raise UserInputError(NO_PROFILE)
    call, organisations = chosen(matches, call_id, names)
    if not get_settings().llm_available:
        raise ExternalAPIError("openrouter", NO_AI)
    limit = get_settings().actions_per_hour
    if await repo.user_actions_last_hour(user_id, "draft_outreach") >= limit:
        raise UserInputError(
            f"You reached the limit of {limit} outreach drafts per hour. "
            "Please wait a little and try again."
        )
    with track_fallbacks() as fallbacks:
        state = await graph().ainvoke(
            {"profile": profile, "call": call, "organisations": organisations, "model": model,
             "user_id": user_id}
        )  # fmt: skip
    usage = Usage(**state["usage"])
    await repo.log_usage(None, "draft_outreach", fallbacks.answered_by(model), usage.input_tokens,
                         usage.output_tokens, usage.cost_usd, user_id=user_id)  # fmt: skip
    result: OutreachDraft = state["draft"]
    statement = ground_statement(result.statement, profile, call)
    role = role_label(statement.role, profile)
    emails, notices = [], []
    for org in organisations:
        email = email_for(org.name, result.emails)
        if email is None:
            notices.append(MISSING_EMAIL.format(name=org.name))
        else:
            emails.append(ground_email(email, org.name, call, role))
    return Outreach(
        call_id=call.id,
        call_title=call.title,
        statement=statement,
        emails=emails,
        notices=notices,
        drafted_at=datetime.now(UTC).isoformat(timespec="seconds"),
        model_notice=fallbacks.notice,
    )
