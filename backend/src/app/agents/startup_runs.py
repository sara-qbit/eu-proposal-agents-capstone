"""The run steps an EU Funding for Startups Action shares (C60): it has no Workspace, so the
per-user limit, the model fallbacks and the usage log are kept per user account."""

from typing import Any

from app.config import get_settings
from app.db import repositories as repo
from app.errors import UserInputError
from app.llm import FallbackLog, Usage, track_fallbacks


async def run_action(
    action: str, runs: str, graph: Any, state: dict, user_id: str, model: str | None
) -> tuple[dict, FallbackLog]:
    """Refuse past the hourly limit ("match searches", "outreach drafts"), run the graph with
    the model fallbacks tracked, and log the run's usage. Returns the final state.

    The run counts from its start (C57): parallel requests cannot all pass, and a run that
    fails keeps its place in the limit."""
    limit = get_settings().actions_per_hour
    row_id = await repo.start_user_action(user_id, action, limit)
    if row_id is None:
        raise UserInputError(
            f"You reached the limit of {limit} {runs} per hour. Please wait a little and try again."
        )
    with track_fallbacks() as fallbacks:
        final = await graph.ainvoke(state)
    usage = Usage(**{k: (final.get("usage") or {}).get(k, 0) for k in Usage.model_fields})
    await repo.finish_user_action(row_id, fallbacks.answered_by(model), usage.input_tokens,
                                  usage.output_tokens, usage.cost_usd)  # fmt: skip
    return final, fallbacks
