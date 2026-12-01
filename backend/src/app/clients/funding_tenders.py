"""EU Funding & Tenders Portal search API client (decision 7). Every response is cached."""

import html
import json
import re
from datetime import UTC, date, datetime, timedelta

import httpx

from app.config import get_settings
from app.db import repositories as repo
from app.domain.calls import Call
from app.errors import ExternalAPIError

PROGRAMME_IDS = {
    "HORIZON": "43108390",
    "DIGITAL": "43152860",
    "CEF": "43251567",
    "H2020": "31045243",
}
PROGRAMME_BY_ID = {v: k for k, v in PROGRAMME_IDS.items()}
STATUS_OPEN, STATUS_FORTHCOMING, STATUS_CLOSED = "31094502", "31094501", "31094503"
CURRENT_TTL = timedelta(hours=24)
CLOSED_TTL = timedelta(days=30)
PAGE_SIZE = 100
MAX_PAGES = 8
PORTAL_DOWN = "The EU Portal is not responding; showing example calls."


def html_to_text(raw: str) -> str:
    text = re.sub(r"<\s*(br|/p|/li|/h\d|/div)\s*/?>", "\n", raw or "", flags=re.I)
    text = re.sub(r"<li[^>]*>", "• ", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t\xa0]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def split_description(raw: str) -> dict[str, str]:
    """Split descriptionByte on its `topicdescriptionkind` headings."""
    parts = re.split(r'<p class="topicdescriptionkind">\s*([^<:]+):?\s*</p>', raw or "")
    sections: dict[str, str] = {}
    for i in range(1, len(parts) - 1, 2):
        sections[parts[i].strip().lower()] = html_to_text(parts[i + 1])
    if not sections and raw:
        sections["scope"] = html_to_text(raw)
    return sections


def action_type(types_of_action: list[str]) -> str:
    joined = " ".join(types_of_action).lower()
    if "research and innovation" in joined:
        return "RIA"
    if "innovation action" in joined:
        return "IA"
    if "coordination and support" in joined:
        return "CSA"
    if "simple grant" in joined:
        return "Simple Grant"
    first = types_of_action[0] if types_of_action else ""
    return re.sub(r"^(HORIZON|DIGITAL|CEF|H2020)\s+", "", first.strip()).rstrip("s")


def _first(meta: dict, key: str, default: str = "") -> str:
    value = meta.get(key) or [default]
    return value[0] if isinstance(value, list) else value


def _date(value: str) -> date | None:
    try:
        return datetime.fromisoformat(value.replace("+0000", "+00:00")).date()
    except (ValueError, AttributeError):
        return None


def _budget(meta: dict, identifier: str) -> tuple[float | None, str]:
    try:
        overview = json.loads(_first(meta, "budgetOverview", "{}"))
    except json.JSONDecodeError:
        return None, ""
    for entries in (overview.get("budgetTopicActionMap") or {}).values():
        for entry in entries:
            if str(entry.get("action", "")).startswith(identifier):
                lo, hi = entry.get("minContribution"), entry.get("maxContribution")
                if not hi:
                    return None, ""
                if lo and lo != hi:
                    return float(hi), f"€{lo / 1e6:g}–{hi / 1e6:g}M"
                return float(hi), f"€{hi / 1e6:g}M"
    return None, ""


def parse_topic(meta: dict, today: date) -> Call | None:
    """Turn one search result's metadata into a Call; None when unusable."""
    identifier = _first(meta, "identifier")
    programme = PROGRAMME_BY_ID.get(_first(meta, "frameworkProgramme"))
    if not identifier or not programme:
        return None
    deadlines = [d for d in (_date(x) for x in meta.get("deadlineDate") or []) if d]
    deadline = max(deadlines) if deadlines else None
    opening = _date(_first(meta, "startDate"))
    if deadline and deadline >= today:
        status = "Forthcoming" if opening and opening > today else "Open"
    else:
        status = "Closed"
    sections = split_description(_first(meta, "descriptionByte"))
    expected = sections.get("expected outcome") or sections.get("expected impact", "")
    scope = sections.get("scope") or sections.get("objective", "")
    main = ("expected outcome", "expected impact", "scope", "objective")
    trl_text = next(
        (v for k, v in sections.items() if k.startswith("technology readiness level")),
        # Missions topics label the TRL box "null": take any other section that mentions a TRL
        next((v for k, v in sections.items() if k not in main and re.search(r"\bTRL", v)), ""),
    )
    cluster = ""
    m = re.match(r"HORIZON-CL(\d)", identifier)
    if m:
        cluster = m.group(1)
    budget_max, budget_text = _budget(meta, identifier)
    return Call(
        id=identifier,
        source="portal",
        programme=programme,
        action_type=action_type(meta.get("typesOfAction") or []),
        cluster=cluster,
        title=html_to_text(_first(meta, "title")),
        call_identifier=_first(meta, "callIdentifier"),
        deadline=deadline,
        deadline_text=_fmt(deadline),
        status=status,
        budget_text=budget_text,
        budget_max=budget_max,
        expected_outcome=expected,
        scope=scope,
        conditions=html_to_text(_first(meta, "topicConditions")),
        trl_text=trl_text,
        url=_first(meta, "url"),
        tags=" ".join(meta.get("keywords") or [])[:500],
    )


def _fmt(d: date | None) -> str:
    return f"{d.day} {d.strftime('%b %Y')}" if d else ""


class FundingTendersClient:
    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self.settings = get_settings()
        self.http = http or httpx.AsyncClient(timeout=30)

    async def _search_page(self, text: str, query: dict, page: int) -> dict:
        params = {
            "apiKey": self.settings.sedia_api_key,
            "text": text,
            "pageSize": str(PAGE_SIZE),
            "pageNumber": str(page),
        }
        files = {
            "query": (None, json.dumps(query), "application/json"),
            "languages": (None, json.dumps(["en"]), "application/json"),
        }
        key = repo.cache_key("POST", self.settings.portal_search_url, {**params, "q": query})
        cached = await repo.cache_get(key, CURRENT_TTL)
        if cached is not None:
            return cached
        try:
            resp = await self.http.post(self.settings.portal_search_url, params=params, files=files)
            resp.raise_for_status()
            body = resp.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ExternalAPIError("portal", PORTAL_DOWN, detail=str(exc)) from exc
        await repo.cache_put(key, "portal", body)
        return body

    async def _search_all(self, text: str, query: dict, max_pages: int, today: date) -> list[Call]:
        calls: dict[str, Call] = {}
        page = 1
        while page <= max_pages:
            body = await self._search_page(text, query, page)
            results = body.get("results") or []
            for result in results:
                call = parse_topic(result.get("metadata") or {}, today)
                # stale index records have no description; topicDetails would confirm them
                if call and call.expected_outcome + call.scope and call.id not in calls:
                    calls[call.id] = call
            total = int(body.get("totalResults") or 0)
            if page * PAGE_SIZE >= total or not results:
                break
            page += 1
        return list(calls.values())

    async def current_calls(self, today: date | None = None) -> list[Call]:
        """All Open / Forthcoming topics of Horizon Europe, Digital Europe and CEF."""
        today = today or datetime.now(UTC).date()
        query = {
            "bool": {
                "must": [
                    {"terms": {"type": ["1"]}},
                    {"terms": {"status": [STATUS_OPEN, STATUS_FORTHCOMING]}},
                    {
                        "terms": {
                            "frameworkProgramme": [
                                PROGRAMME_IDS[p] for p in ("HORIZON", "DIGITAL", "CEF")
                            ]
                        }
                    },  # noqa: E501
                ]
            }
        }
        calls = await self._search_all("***", query, MAX_PAGES, today)
        return [c for c in calls if c.status != "Closed"]

    async def closed_h2020_calls(self, text: str, today: date | None = None) -> list[Call]:
        """Closed Horizon 2020 topics matching the idea (learning only)."""
        today = today or datetime.now(UTC).date()
        query = {
            "bool": {
                "must": [
                    {"terms": {"type": ["1"]}},
                    {"terms": {"frameworkProgramme": [PROGRAMME_IDS["H2020"]]}},
                ]
            }
        }
        calls = await self._search_all(text.strip() or "***", query, 1, today)
        for c in calls:
            c.status = "Closed"
        return calls[:30]
