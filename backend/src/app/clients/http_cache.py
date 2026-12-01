"""Cached GET for external JSON/text APIs (every response is cached in PostgreSQL)."""

from datetime import timedelta
from typing import Any

import httpx

from app.db import repositories as repo
from app.errors import ExternalAPIError


async def cached_get(
    http: httpx.AsyncClient,
    source: str,
    url: str,
    params: dict[str, Any] | None,
    *,
    ttl: timedelta,
    down_message: str,
    secret_params: dict[str, str] | None = None,
    as_text: bool = False,
) -> Any:
    """GET with a PostgreSQL cache. `secret_params` (API keys) never enter the cache key."""
    key = repo.cache_key("GET", url, params)
    cached = await repo.cache_get(key, ttl)
    if cached is not None:
        return cached["text"] if as_text else cached
    try:
        resp = await http.get(url, params={**(params or {}), **(secret_params or {})})
        resp.raise_for_status()
        body: Any = {"text": resp.text} if as_text else resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise ExternalAPIError(source, down_message, detail=f"{url}: {exc}") from exc
    await repo.cache_put(key, source, body)
    return body["text"] if as_text else body
