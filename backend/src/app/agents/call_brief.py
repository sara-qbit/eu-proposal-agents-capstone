"""The call brief (v1.5): what the selected call asks for, extracted once from its full text and
cached. It numbers the Expected Outcomes (EO1…) and Scope items (S1…) so every agent, the
Project list and the coverage checks refer to the same items."""

import logging
import re
from datetime import timedelta

from app.agents.schemas import CallBrief, LinkedItem, Regulation
from app.config import get_settings
from app.db import repositories as repo
from app.domain.calls import Call
from app.errors import AppError
from app.llm import Usage, structured_call
from app.prompts import data_block, render

log = logging.getLogger(__name__)

BRIEF_TTL = timedelta(days=30)
BRIEF_VERSION = 2  # v1.6.2: only regulations and initiatives related to the call's subject
LINK_SENTENCE = r"[^.]*\b(?:build on|synerg\w*|cooperat\w* with|link with)\b[^.]*\."

# Regulations recognised without an LLM (preview mode and a safety net for the LLM brief).
KNOWN_REGULATIONS = {
    r"\bAI Act\b|Artificial Intelligence Act": "AI Act",
    r"\bGDPR\b|General Data Protection Regulation": "GDPR",
    r"European Health Data Space|\bEHDS\b": "European Health Data Space (EHDS)",
    r"Medical Devices? Regulation|\bMDR\b": "Medical Device Regulation (MDR)",
    r"In Vitro Diagnostic|\bIVDR\b": "In Vitro Diagnostic Regulation (IVDR)",
    r"\bData Act\b": "Data Act",
    r"Data Governance Act": "Data Governance Act",
    r"Cyber Resilience Act": "Cyber Resilience Act",
    r"\bNIS ?2\b": "NIS2 Directive",
    r"Cybersecurity Act": "Cybersecurity Act",
    r"European Green Deal": "European Green Deal",
    r"Renewable Energy Directive": "Renewable Energy Directive",
}


# Rules that apply to every Horizon Europe call are not specific to a topic: never listed in a brief.  # noqa: E501
GENERAL_RULES = re.compile(
    r"Regulation \(EU\) 2021/695|Horizon Europe (?:Framework )?Programme\b|Financial Regulation|"
    r"lump[- ]sum|Euratom|Atomic Energy Community|Research and Training Programme|General Annex|"
    r"\bEUCI\b|classified (?:and|or) sensitive|Model Grant Agreement|Programme Guide|"
    r"Rules for Participation",
    re.IGNORECASE,
)


def drop_general_rules(brief: CallBrief) -> CallBrief:
    """Keep only the regulations and initiatives related to the call's own subject."""
    brief.regulations = [r for r in brief.regulations if not GENERAL_RULES.search(r.name)]
    brief.linked_items = [x for x in brief.linked_items if not GENERAL_RULES.search(x.name)]
    return brief


def _lines(text: str) -> list[str]:
    out = []
    for raw in re.split(r"\n+|(?<=[.;:])\s+(?=[•\-–*])", text or ""):
        line = raw.strip(" •-–*\t")
        if len(line) > 25:
            out.append(line[:300])
    return out


def regulations_in(text: str) -> list[Regulation]:
    found = []
    for pattern, name in KNOWN_REGULATIONS.items():
        if re.search(pattern, text or "", re.IGNORECASE):
            found.append(Regulation(name=name, why="Named in the call text."))
    return found


def heuristic_brief(call: Call) -> CallBrief:
    """A brief from the call text without an LLM (preview mode)."""
    text = f"{call.expected_outcome}\n{call.scope}\n{call.conditions}"
    linked = [
        LinkedItem(name=s.strip()[:160], kind="other", how_to_relate="Named in the call text.")
        for s in re.findall(LINK_SENTENCE, text)
    ][:6]
    return CallBrief(
        expected_outcomes=[x for x in _lines(call.expected_outcome)
                           if not x.lower().startswith(("project results", "proposals are"))][:10],
        scope_items=_lines(call.scope)[:12],
        required_activities=[],
        linked_items=linked,
        regulations=regulations_in(text),
        cross_cutting=[],
    )  # fmt: skip


def _cache_key(call: Call) -> str:
    return repo.cache_key("BRIEF", call.id, {"v": BRIEF_VERSION, "len": len(call.scope)})


async def cached_brief(call: Call) -> CallBrief | None:
    body = await repo.cache_get(_cache_key(call), BRIEF_TTL)
    return CallBrief.model_validate(body) if body else None


async def get_call_brief(call: Call, model_key: str | None) -> tuple[CallBrief, Usage]:
    """The cached brief, or a new one (LLM when available, else from the text)."""
    cached = await cached_brief(call)
    if cached:
        return cached, Usage()
    if not get_settings().llm_available:
        return heuristic_brief(call), Usage()
    text = (
        f"Title: {call.title}\n\nExpected Outcome:\n{call.expected_outcome}\n\n"
        f"Scope:\n{call.scope}\n\nConditions:\n{call.conditions[:6000]}"
    )
    try:
        brief, usage = await structured_call(
            CallBrief, render("call_brief"), data_block("call text", text), model_key=model_key
        )
    except AppError as exc:
        log.warning("Call brief for %s failed: %s", call.id, exc.detail or exc.user_message)
        return heuristic_brief(call), Usage()
    known = {r.name.lower() for r in brief.regulations}
    for reg in regulations_in(text):  # never miss a regulation the text names explicitly
        if not any(reg.name.split(" (")[0].lower() in k for k in known):
            brief.regulations.append(reg)
    brief = drop_general_rules(brief)
    await repo.cache_put(_cache_key(call), "brief", brief.model_dump())
    return brief, usage


def brief_text(brief: CallBrief) -> str:
    """The brief as numbered lines for the agents' context."""
    parts = []
    if brief.expected_outcomes:
        parts.append("Expected Outcomes: " + " ".join(
            f"EO{i + 1}: {x}" for i, x in enumerate(brief.expected_outcomes)))  # fmt: skip
    if brief.scope_items:
        parts.append("Scope items: " + " ".join(
            f"S{i + 1}: {x}" for i, x in enumerate(brief.scope_items)))  # fmt: skip
    if brief.required_activities:
        parts.append("Activities the call requires: " + "; ".join(brief.required_activities))
    if brief.linked_items:
        parts.append("Projects and initiatives the call names: " + "; ".join(
            f"{x.name} ({x.how_to_relate})" for x in brief.linked_items))  # fmt: skip
    if brief.regulations:
        parts.append("Regulations to respect: " + "; ".join(
            f"{x.name} ({x.why})" for x in brief.regulations))  # fmt: skip
    if brief.cross_cutting:
        parts.append("Cross-cutting expectations: " + "; ".join(brief.cross_cutting))
    return "\n".join(parts)
