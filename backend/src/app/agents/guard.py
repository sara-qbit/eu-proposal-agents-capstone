"""Security guard (optional task Medium 8): input checks before an LLM sees user text.

1. Length limits (in the Action runner).
2. An on-topic / prompt-injection check for free chat messages (one cheap structured call).
3. A rate limit: at most `actions_per_hour` agent Actions per Workspace.
Fetched text (papers, calls, Portal) is always wrapped as untrusted data in prompts.
"""

from pydantic import BaseModel, Field

from app.config import get_settings
from app.db import repositories as repo
from app.errors import AppError, UserInputError
from app.llm import Usage, structured_call
from app.prompts import data_block, render

REFUSAL = (
    "I can only help with EU funding proposals: calls, consortium, ideas, planning and drafts. "
    "Please rephrase your message."
)


class GuardVerdict(BaseModel):
    allowed: bool = Field(description="True if the message is a genuine request about the proposal")
    reason: str


async def check_message(text: str, model: str | None) -> Usage:
    """Raise UserInputError for off-topic or prompt-injection messages."""
    try:
        verdict, usage = await structured_call(
            GuardVerdict, render("guard"), data_block("user message", text[:2000]), model_key=model
        )
    except AppError:
        return Usage()  # fail open on guard errors: the agent prompts still treat input as data
    if not verdict.allowed:
        raise UserInputError(REFUSAL, field="message", detail=verdict.reason)
    return usage


async def check_rate_limit(workspace_id: str) -> None:
    limit = get_settings().actions_per_hour
    if await repo.actions_last_hour(workspace_id) >= limit:
        raise UserInputError(
            f"You reached the limit of {limit} agent actions per hour for this workspace. "
            "Please wait a little and try again."
        )
