"""arXiv client: preprints (Atom API) and HTML full text. Max 1 request / 3 s (ToU), cached."""

import asyncio
import time
import xml.etree.ElementTree as ET
from datetime import timedelta

import httpx
from pydantic import BaseModel, Field

from app.clients.funding_tenders import html_to_text
from app.db import repositories as repo
from app.errors import ExternalAPIError

API = "https://export.arxiv.org/api/query"
HTML = "https://arxiv.org/html/{id}"
TTL_SEARCH = timedelta(days=7)
TTL_TEXT = timedelta(days=90)
DOWN = "arXiv is not responding; the agent continues without preprints."
NS = {"a": "http://www.w3.org/2005/Atom"}
MIN_INTERVAL = 3.0

_lock = asyncio.Lock()
_last_request = 0.0


class Preprint(BaseModel):
    id: str
    title: str
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    summary: str = ""
    url: str = ""

    def citation(self) -> str:
        names = ", ".join(self.authors[:3]) + (" et al." if len(self.authors) > 3 else "")
        return f"{names} ({self.year}). {self.title}. arXiv:{self.id}. {self.url}"


async def _polite_get(http: httpx.AsyncClient, url: str, params: dict | None = None) -> str:
    """One request at a time, at least 3 s apart, for the whole process."""
    global _last_request
    async with _lock:
        wait = MIN_INTERVAL - (time.monotonic() - _last_request)
        if wait > 0:
            await asyncio.sleep(wait)
        try:
            resp = await http.get(url, params=params, follow_redirects=True)
            resp.raise_for_status()
            return resp.text
        except httpx.HTTPError as exc:
            raise ExternalAPIError("arxiv", DOWN, detail=f"{url}: {exc}") from exc
        finally:
            _last_request = time.monotonic()


def parse_feed(xml: str) -> list[Preprint]:
    root = ET.fromstring(xml)
    out = []
    for e in root.findall("a:entry", NS):
        raw_id = (e.findtext("a:id", "", NS) or "").rsplit("/abs/", 1)[-1]
        published = e.findtext("a:published", "", NS) or ""
        out.append(
            Preprint(
                id=raw_id,
                title=" ".join((e.findtext("a:title", "", NS) or "").split()),
                authors=[a.findtext("a:name", "", NS) for a in e.findall("a:author", NS)],
                year=int(published[:4]) if published[:4].isdigit() else None,
                summary=" ".join((e.findtext("a:summary", "", NS) or "").split()),
                url=f"https://arxiv.org/abs/{raw_id}",
            )
        )
    return out


class ArxivClient:
    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self.http = http or httpx.AsyncClient(timeout=40)

    async def search(self, text: str, *, limit: int = 8) -> list[Preprint]:
        words = [w for w in text.replace('"', " ").split() if len(w) > 2][:8]
        query = " AND ".join(f"abs:{w}" for w in words) or "all:research"
        params = {
            "search_query": query,
            "sortBy": "relevance",
            "max_results": str(min(limit, 25)),
        }
        key = repo.cache_key("GET", API, params)
        cached = await repo.cache_get(key, TTL_SEARCH)
        if cached is None:
            xml = await _polite_get(self.http, API, params)
            cached = {"text": xml}
            await repo.cache_put(key, "arxiv", cached)
        try:
            return parse_feed(cached["text"])
        except ET.ParseError as exc:
            raise ExternalAPIError("arxiv", DOWN, detail=str(exc)) from exc

    async def is_cached(self, arxiv_id: str) -> bool:
        key = repo.cache_key("GET", HTML.format(id=arxiv_id), None)
        return await repo.cache_get(key, TTL_TEXT) is not None

    async def fulltext(self, arxiv_id: str, *, max_chars: int = 60000) -> str:
        """HTML full text (cached); used only for internal RAG, always cited and linked."""
        url = HTML.format(id=arxiv_id)
        key = repo.cache_key("GET", url, None)
        cached = await repo.cache_get(key, TTL_TEXT)
        if cached is None:
            html = await _polite_get(self.http, url)
            body = html.split("<article", 1)[-1] if "<article" in html else html
            cached = {"text": html_to_text(body)[:max_chars]}
            await repo.cache_put(key, "arxiv", cached)
        return cached["text"]
