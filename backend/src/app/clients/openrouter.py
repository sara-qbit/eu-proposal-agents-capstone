"""OpenRouter's public model list (IDs and prices), cached in PostgreSQL for a day."""

from datetime import timedelta

import httpx
from pydantic import BaseModel

from app.clients.http_cache import cached_get
from app.config import get_settings

TTL = timedelta(days=1)
DOWN = "OpenRouter's model list is not available."


class OpenRouterModel(BaseModel):
    id: str
    price_in: float | None = None  # USD per 1M input tokens
    price_out: float | None = None  # USD per 1M output tokens


def _per_million(value: object) -> float | None:
    try:
        return float(value) * 1e6  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


async def fetch_models(http: httpx.AsyncClient | None = None) -> list[OpenRouterModel]:
    """Every model OpenRouter offers. Raises ExternalAPIError when the list cannot be read."""
    url = f"{get_settings().openrouter_base_url.rstrip('/')}/models"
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
