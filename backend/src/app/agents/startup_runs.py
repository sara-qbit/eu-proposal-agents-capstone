"""The run steps an EU Funding for Startups Action shares (C60): it has no Workspace, so the
per-user limit, the model fallbacks and the usage log are kept per user account."""

from typing import Any

from app.agents.guard import GuardCheck
from app.config import get_settings
from app.db import repositories as repo
from app.errors import UserInputError
from app.llm import FallbackLog, Usage, resolve_model, track_fallbacks


async def log_guard(check: GuardCheck, model: str | None, user_id: str) -> None:
    """The guard's own LLM call, logged for the user (it answered, so it cost)."""
    await repo.log_usage(None, "guard", resolve_model(model), check.usage.input_tokens,
                         check.usage.output_tokens, check.usage.cost_usd,
                         user_id=user_id)  # fmt: skip


async def run_action(
    action: str, runs: str, graph: Any, state: dict, user_id: str, model: str | None
) -> tuple[dict, FallbackLog]:
    """Refuse past the hourly limit ("match searches", "outreach drafts"), run the graph with
    the model fallbacks tracked, and log the run's usage. Returns the final state."""
    limit = get_settings().actions_per_hour
    if await repo.user_actions_last_hour(user_id, action) >= limit:
        raise UserInputError(
            f"You reached the limit of {limit} {runs} per hour. Please wait a little and try again."
        )
    with track_fallbacks() as fallbacks:
        final = await graph.ainvoke(state)
    usage = Usage(**{k: (final.get("usage") or {}).get(k, 0) for k in Usage.model_fields})
    await repo.log_usage(None, action, fallbacks.answered_by(model), usage.input_tokens,
                         usage.output_tokens, usage.cost_usd, user_id=user_id)  # fmt: skip
    return final, fallbacks
