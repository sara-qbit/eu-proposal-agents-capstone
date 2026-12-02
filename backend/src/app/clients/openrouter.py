"""OpenRouter's public model lists (chat and embeddings: IDs and prices), cached in PostgreSQL.

The cache lives a little shorter than the model check's re-check interval, so each hourly
check reads OpenRouter again."""

from datetime import timedelta

import httpx
from pydantic import BaseModel

from app.clients.http_cache import cached_get
from app.config import get_settings

TTL = timedelta(minutes=55)
DOWN = "OpenRouter's model list is not available."


class OpenRouterModel(BaseModel):
    id: str
    price_in: float | None = None  # USD per 1M input tokens
    price_out: float | None = None  # USD per 1M output tokens


def _per_million(value: object) -> float | None:
    """USD per token as USD per 1M tokens; None when missing or variable (OpenRouter: -1)."""
    try:
        price = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None
    return price * 1e6 if price >= 0 else None


async def fetch_models(
    http: httpx.AsyncClient | None = None, *, embeddings: bool = False
) -> list[OpenRouterModel]:
    """Every chat (or embedding) model OpenRouter offers. Raises ExternalAPIError when the list
    cannot be read."""
    path = "embeddings/models" if embeddings else "models"
    url = f"{get_settings().openrouter_base_url.rstrip('/')}/{path}"
    own = http is None
    http = http or httpx.AsyncClient(timeout=20)
    try:
        body = await cached_get(http, "openrouter", url, None, ttl=TTL, down_message=DOWN)
    finally:
        if own:
            await http.aclose()
    out = []
    for item in body.get("data") or []:
        if isinstance(item, dict) and item.get("id"):
            pricing = item.get("pricing") or {}
            out.append(
                OpenRouterModel(
                    id=item["id"],
                    price_in=_per_million(pricing.get("prompt")),
                    price_out=_per_million(pricing.get("completion")),
                )
            )
    return out
