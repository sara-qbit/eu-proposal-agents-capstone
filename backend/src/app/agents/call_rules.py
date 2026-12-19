"""Rules for a target: general rules + call-specific conditions (LLM-extracted once, cached)."""

import logging
from typing import Literal

from pydantic import BaseModel, Field

from app.db import repositories as repo
from app.domain.calls import Call, RequiredType, Rules
from app.domain.rules_table import EXAMPLE_CALLS, GENERAL, general_rules_for
from app.domain.workspace import ORG_KIND
from app.errors import AppError
from app.llm import Usage, structured_call
from app.prompts import data_block, render

log = logging.getLogger(__name__)
MAX_CONDITIONS_CHARS = 8000


class ExtractedCondition(BaseModel):
    kind: Literal[
        "min_partners",
        "min_countries",
        "min_member_states",
        "member_states_only",
        "no_other_countries",
        "required_partner_type",
        "other",
    ]
    value: str = ""
    label: str
    quote: str
    confident: bool


class ExtractedConditions(BaseModel):
    conditions: list[ExtractedCondition] = Field(default_factory=list)


class Target(BaseModel):
    id: str
    title: str
    meta: str
    rules: Rules
    call: Call | None = None


def merge_conditions(base: Rules, extracted: ExtractedConditions) -> Rules:
    """Apply confident conditions; uncertain ones become 'check yourself' quotes."""
    rules = base.model_copy(deep=True)
    for cond in extracted.conditions:
        if not cond.confident:
            rules.uncertain.append(f"{cond.label}: “{cond.quote}”")
            continue
        try:
            number = int(cond.value) if cond.value.strip().isdigit() else None
            match cond.kind:
                case "min_partners" if number:
                    rules.min_partners = max(rules.min_partners, number)
                case "min_countries" if number:
                    rules.min_countries = max(rules.min_countries, number)
                case "min_member_states" if number:
                    rules.min_ms = max(rules.min_ms, number)
                case "member_states_only":
                    rules.ms_only, rules.allow_other = True, False
                case "no_other_countries":
                    rules.allow_other = False
                case "required_partner_type" if cond.value.strip().upper() in ORG_KIND:
                    rules.require.append(
                        RequiredType(types=[cond.value.strip().upper()], label=cond.label)
                    )
                case _:
                    rules.text.append(f"{cond.label} (not checked here)")
                    continue
            rules.text.append(cond.label)
        except ValueError:
            rules.uncertain.append(f"{cond.label}: “{cond.quote}”")
    return rules


async def extract_call_rules(call: Call, model_key: str | None) -> tuple[Rules, Usage]:
    """General rules for the programme, merged with the call's own conditions (cached per call)."""
    cached = await repo.get_call_rules(call.id)
    if cached is not None:
        return cached, Usage()
    base = general_rules_for(call)
    if call.closed or not call.conditions.strip():
        return base, Usage()
    try:
        extracted, usage = await structured_call(
            ExtractedConditions,
            render("eligibility_rules"),
            data_block("call conditions", call.conditions[:MAX_CONDITIONS_CHARS]),
            model_key=model_key,
        )
    except AppError as exc:
        log.warning("Call rules not extracted for %s: %s", call.id,
                    exc.detail or exc.user_message)  # fmt: skip
        unchecked = base.model_copy(update={"call_rules_checked": False})
        return unchecked, Usage()
    rules = merge_conditions(base, extracted)
    await repo.save_call_rules(call.id, rules)
    return rules, usage


async def resolve_target(target_id: str, model_key: str | None) -> tuple[Target, Usage]:
    if target_id in GENERAL:
        g = GENERAL[target_id]
        return Target(id=target_id, title=g["title"], meta=g["meta"], rules=g["rules"]), Usage()
    example = next((c for c in EXAMPLE_CALLS if c.id == target_id), None)
    if example:
        meta = f"{example.programme} · {example.action_type} · Deadline {example.deadline_text}"
        return (
            Target(
                id=example.id,
                title=example.title,
                meta=meta,
                rules=example.example_rules or Rules(),
                call=example,
            ),
            Usage(),
        )
    call = await repo.get_call(target_id)
    if call is None:
        g = GENERAL["gen-RIA"]
        return Target(id="gen-RIA", title=g["title"], meta=g["meta"], rules=g["rules"]), Usage()
    rules, usage = await extract_call_rules(call, model_key)
    deadline = call.deadline_text or "—"
    meta = f"{call.programme} · {call.action_type} · Deadline {deadline}"
    return Target(id=call.id, title=call.title, meta=meta, rules=rules, call=call), usage


async def cached_rules_for(call: Call) -> Rules:
    """Rules for Search badges: never calls the LLM (cached call rules or general rules)."""
    if call.example_rules is not None:
        return call.example_rules
    return await repo.get_call_rules(call.id) or general_rules_for(call)
