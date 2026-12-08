"""Security guard (optional task Medium 8): input checks before an LLM sees user text.

1. Length limits (in the Action runner and the Workspace API, `domain/limits.py`).
2. An on-topic / prompt-injection check for free chat messages (one cheap structured call).
   It fails closed: when the guard model cannot answer, the message is marked unchecked and
   the Action runs restricted (no tools) or is refused.
3. A rate limit: at most `actions_per_hour` agent Actions per Workspace.
Fetched text (papers, calls, Portal) is always wrapped as untrusted data in prompts, but the
security boundary is the tool allowlist and tool budget enforced in the graph (graphs/react.py).
"""

import logging
from dataclasses import dataclass, field

from pydantic import BaseModel, Field

from app.config import get_settings
from app.db import repositories as repo
from app.domain.limits import GUARD_INPUT_MAX
from app.errors import AppError, UserInputError
from app.llm import Usage, resolve_model, structured_call
from app.prompts import data_block, render

log = logging.getLogger(__name__)

REFUSAL = (
    "I can only help with EU funding proposals: calls, consortium, ideas, planning and drafts. "
    "Please rephrase your message."
)


class GuardVerdict(BaseModel):
    allowed: bool = Field(description="True if the message is a genuine request about the proposal")
    reason: str


@dataclass
class GuardCheck:
    """`checked` is False when the guard model could not judge the message (fail closed)."""

    checked: bool
    usage: Usage = field(default_factory=Usage)


async def check_message(
    text: str, model: str | None, *, workspace_id: str | None, user_id: str | None
) -> GuardCheck:
    """Raise UserInputError for off-topic or prompt-injection messages.

    Any guard failure returns an unchecked result: the caller must then refuse the message or
    answer it in a restricted run without tools, never treat it as checked. When the guard model
    answered, its call is logged for the Workspace (or, without one, the user), whether it
    allowed the message or refused it (C62).
    """
    try:
        verdict, usage = await structured_call(
            GuardVerdict, render("guard"), data_block("user message", text[:GUARD_INPUT_MAX]),
            model_key=model, fallback=False,  # a smaller model must not judge injections
        )  # fmt: skip
    except AppError as exc:  # the guard model is down or answered out of schema
        log.warning("Guard unavailable, message unchecked: %s", exc.detail or exc.user_message)
        return GuardCheck(checked=False)
    except Exception:  # noqa: BLE001 - a guard bug must fail closed too, never "allowed"
        log.exception("Guard crashed, message unchecked")
        return GuardCheck(checked=False)
    await repo.log_usage(workspace_id, "guard", resolve_model(model), usage.input_tokens,
                         usage.output_tokens, usage.cost_usd, user_id=user_id)  # fmt: skip
    if not verdict.allowed:
        raise UserInputError(REFUSAL, field="message", detail=verdict.reason)
    return GuardCheck(checked=True, usage=usage)


async def check_rate_limit(workspace_id: str) -> None:
    limit = get_settings().actions_per_hour
    if await repo.actions_last_hour(workspace_id) >= limit:
        raise UserInputError(
            f"You reached the limit of {limit} agent actions per hour for this workspace. "
            "Please wait a little and try again."
        )
