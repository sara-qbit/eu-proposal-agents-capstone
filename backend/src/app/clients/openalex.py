"""OpenAlex client: papers, CORDIS Projects (awards, provenance:cordis) and organisations.

Cost rules (research #5): search costs 10x a filter, so resolve the topic once and then filter;
never download content (100x). Every response is cached in PostgreSQL.
"""

from datetime import UTC, datetime, timedelta

import httpx
from pydantic import BaseModel, Field

from app.clients.http_cache import cached_get
from app.config import get_settings
from app.domain.startups import WIDENING_ISO

BASE = "https://api.openalex.org"
TTL = timedelta(days=30)
DOWN = "OpenAlex is not responding; the agent continues without papers and organisations."
EC_FUNDER = "F4320320300"
ORG_TYPE = {
    "education": "HE",
    "facility": "RES",
    "nonprofit": "NGO",
    "company": "COMP",
    "government": "PUB",
    "healthcare": "PUB",
    "archive": "RES",
    "other": "RES",
    "funder": "PUB",
}


class Topic(BaseModel):
    id: str
    name: str
    field: str = ""


class Paper(BaseModel):
    id: str
    doi: str = ""
    title: str
    year: int | None = None
    cited_by: int = 0
    authors: list[str] = Field(default_factory=list)
    venue: str = ""
    abstract: str = ""
    url: str = ""

    def citation(self) -> str:
        names = ", ".join(self.authors[:3]) + (" et al." if len(self.authors) > 3 else "")
        doi = f" https://doi.org/{self.doi}" if self.doi else ""
        return f"{names} ({self.year}). {self.title}.{doi}".strip()


class CordisProject(BaseModel):
    id: str
    title: str
    scheme: str = ""
    amount: float | None = None
    start: str = ""
    end: str = ""
    coordinator: str = ""
    coordinator_country: str = ""
    url: str = ""
    outputs: int = 0


class CoordinatedProject(BaseModel):
    """A CORDIS Project and the organisation that coordinates it (ticket 17). People are never
    read: the award's lead investigator is used only for its organisation's name."""

    id: str
    title: str
    year: int | None = None
    scheme: str = ""
    url: str = ""
    coordinator: str = ""
    coordinator_id: str = ""  # OpenAlex institution id, when OpenAlex knows the organisation
    country: str = ""


class Organisation(BaseModel):
    id: str
    name: str
    country: str = ""
    type: str = ""  # our org type (HE/RES/PUB/SME/COMP/NGO)
    cordis_projects: int = 0
    papers: int = 0
    widening: bool = False  # in a Widening country (ticket 24)


# EU Member States + main Horizon Europe associated countries (ISO-2), for partner suggestions
ELIGIBLE_COUNTRIES = [
    "AT",
    "BE",
    "BG",
    "HR",
    "CY",
    "CZ",
    "DK",
    "EE",
    "FI",
    "FR",
    "DE",
    "GR",
    "HU",
    "IE",
    "IT",
    "LV",
    "LT",
    "LU",
    "MT",
    "NL",
    "PL",
    "PT",
    "RO",
    "SK",
    "SI",
    "ES",
    "SE",
    "NO",
    "IS",
    "GB",
    "CH",
    "IL",
    "TR",
    "RS",
    "UA",
    "MD",
    "GE",
    "AM",
    "AL",
    "BA",
    "ME",
    "MK",
    "TN",
    "FO",
    "NZ",
    "CA",
    "KR",
]
# Bias mitigation (ticket 24, the user's choice): the evidence ranking favours large Western
# organisations (audit: 8.8% Widening vs 22.2% of Horizon Europe beneficiaries), so at least
# WIDENING_QUOTA of the suggestions come from Widening countries when the evidence has them.
WIDENING_QUOTA = 3
STOP = set(
    [
        "and",
        "or",
        "of",
        "the",
        "for",
        "in",
        "on",
        "with",
        "to",
        "a",
        "an",
        "by",
        "from",
        "as",
        "at",
        "is",
        "are",
        "its",
        "into",
        "via",
        "based",
    ]
)

# Words of a request, not of a topic ("recent highly cited papers on ..."): kept, they chose an
# unrelated OpenAlex topic (C71).
FILLER = frozenset({
    "recent", "latest", "new", "novel", "highly", "cited", "citation", "citations", "top",
    "best", "most", "important", "key", "relevant", "find", "show", "list", "give", "search",
    "paper", "papers", "article", "articles", "publication", "publications", "work", "works",
    "study", "studies", "research", "review", "reviews", "survey", "literature", "state", "art",
    "approaches", "methods", "advances", "trends", "about", "using", "related", "topic",
})  # fmt: skip


def keywords(text: str, n: int = 4, *, drop: frozenset[str] = frozenset()) -> str:
    """OpenAlex search ANDs every word: keep a few distinctive keywords."""
    words = [w.strip(",.;:()/") for w in text.split()]
    kept = [w for w in words if len(w) > 2 and w.lower() not in STOP | drop]
    return " ".join(dict.fromkeys(kept[:n]))


def paper_keywords(text: str, n: int = 8) -> str:
    """The keywords of a paper request, without its request words (C71)."""
    return keywords(text, n, drop=FILLER)


def shares_keyword(title: str, text: str) -> bool:
    """Whether a title has one of the text's paper keywords (case ignored)."""
    words = {w.lower() for w in paper_keywords(text).split()}
    return bool(words & {w.strip(",.;:()/?").lower() for w in title.split()})


def abstract_from_index(index: dict[str, list[int]] | None) -> str:
    if not index:
        return ""
    words: dict[int, str] = {}
    for word, positions in index.items():
        for pos in positions:
            words[pos] = word
    return " ".join(words[i] for i in sorted(words))


def short_id(openalex_id: str) -> str:
    return openalex_id.rsplit("/", 1)[-1]


def with_widening_quota(ranked: list[Organisation], limit: int) -> list[Organisation]:
    """The top `limit` by evidence, with the best-evidenced Widening organisations in place of
    the last others until WIDENING_QUOTA of them are in (as far as the list has them). Each
    keeps its place in the evidence order."""
    top = ranked[:limit]
    others = [i for i, o in enumerate(top) if not o.widening]
    missing = min(WIDENING_QUOTA - (len(top) - len(others)), len(others))
    extra = [o for o in ranked[limit:] if o.widening][: max(missing, 0)]
    if not extra:
        return top
    dropped = set(others[len(others) - len(extra) :])
    return [o for i, o in enumerate(top) if i not in dropped] + extra


class OpenAlexClient:
    def __init__(self, http: httpx.AsyncClient | None = None) -> None:
        self.http = http or httpx.AsyncClient(timeout=30)
        key = get_settings().openalex_api_key
        self.secret = {"api_key": key} if key else {}

    async def _get(self, path: str, params: dict) -> dict:
        return await cached_get(
            self.http, "openalex", f"{BASE}{path}", params,
            ttl=TTL, down_message=DOWN, secret_params=self.secret,
        )  # fmt: skip

    async def resolve_topic(self, text: str) -> Topic | None:
        body = await self._get("/topics", {"search": keywords(text, 5), "per_page": "1"})
        results = body.get("results") or []
        if not results:
            return None
        t = results[0]
        return Topic(
            id=short_id(t["id"]),
            name=t.get("display_name", ""),
            field=(t.get("field") or {}).get("display_name", ""),
        )

    async def search_papers(
        self, text: str, *, topic_id: str = "", eu_funded: bool = False, limit: int = 8
    ) -> list[Paper]:
        year = datetime.now(UTC).year
        filters = [f"publication_year:{year - 5}-{year}", "type:article"]
        if topic_id:
            filters.append(f"topics.id:{topic_id}")
        else:
            filters.append(f"title_and_abstract.search:{keywords(text, 5)}")
        if eu_funded:
            filters.append(f"funders.id:{EC_FUNDER}")
        body = await self._get(
            "/works",
            {
                "filter": ",".join(filters),
                "sort": "cited_by_count:desc",
                "per_page": str(min(limit, 25)),
                "select": "id,doi,display_name,publication_year,cited_by_count,authorships,"
                "primary_location,abstract_inverted_index",
            },
        )
        papers = []
        for w in body.get("results") or []:
            loc = w.get("primary_location") or {}
            papers.append(
                Paper(
                    id=short_id(w["id"]),
                    doi=(w.get("doi") or "").removeprefix("https://doi.org/"),
                    title=w.get("display_name") or "",
                    year=w.get("publication_year"),
                    cited_by=w.get("cited_by_count") or 0,
                    authors=[
                        (a.get("author") or {}).get("display_name", "")
                        for a in (w.get("authorships") or [])[:6]
                    ],
                    venue=((loc.get("source") or {}).get("display_name")) or "",
                    abstract=abstract_from_index(w.get("abstract_inverted_index"))[:2500],
                    url=w.get("doi") or w["id"],
                )
            )
        return papers

    async def work_titles(self, doi: str = "", title: str = "") -> list[str]:
        """The titles of the works OpenAlex has with this DOI, or whose title matches (a filter
        request, cached). Used to check that a cited paper exists (ticket 24)."""
        flt = f"doi:{doi.lower()}" if doi else f"title.search:{title.replace(',', ' ')[:200]}"
        body = await self._get(
            "/works", {"filter": flt, "per_page": "5", "select": "id,doi,display_name"}
        )
        return [w.get("display_name") or "" for w in body.get("results") or []]

    async def find_cordis_projects(self, text: str, *, limit: int = 8) -> list[CordisProject]:
        year = datetime.now(UTC).year
        body = await self._get(
            "/awards",
            {
                "search": keywords(text, 5),
                "filter": f"provenance:cordis,start_year:{year - 8}-{year}",
                "per_page": str(min(limit, 25)),
            },
        )
        projects = []
        for a in body.get("results") or []:
            inst = (a.get("institution_awarded") or [{}])[0] or {}
            projects.append(
                CordisProject(
                    id=a.get("funder_award_id") or short_id(a["id"]),
                    title=a.get("display_name") or "",
                    scheme=a.get("funder_scheme") or "",
                    amount=a.get("amount"),
                    start=a.get("start_date") or "",
                    end=a.get("end_date") or "",
                    coordinator=inst.get("display_name", ""),
                    coordinator_country=inst.get("country_code", ""),
                    url=a.get("landing_page_url") or "",
                    outputs=a.get("funded_outputs_count") or 0,
                )
            )
        return projects

    async def find_organisations(
        self, text: str, *, countries: list[str] | None = None, limit: int = 10
    ) -> list[Organisation]:
        """Organisations ranked by CORDIS projects + papers on the topic (grouped counts).
        Tries 4 keywords, then 2, because OpenAlex search ANDs every word."""
        countries = countries or ELIGIBLE_COUNTRIES
        for n in (4, 2):
            orgs = await self._find_organisations(keywords(text, n), countries, limit)
            if orgs:
                return orgs
        return []

    async def _find_organisations(
        self, text: str, countries: list[str], limit: int
    ) -> list[Organisation]:
        year = datetime.now(UTC).year
        awards = await self._get(
            "/awards",
            {
                "search": text[:150],
                "filter": f"provenance:cordis,start_year:{year - 8}-{year}",
                "group_by": "institution_awarded.id",
            },
        )
        work_filter = [
            f"title_and_abstract.search:{text[:150]}",
            f"publication_year:{year - 5}-{year}",
        ]
        work_filter.append("authorships.institutions.country_code:" + "|".join(countries[:100]))
        works = await self._get(
            "/works",
            {"filter": ",".join(work_filter), "group_by": "authorships.institutions.lineage"},
        )
        scores: dict[str, Organisation] = {}
        for g in awards.get("group_by") or []:
            oid = short_id(str(g.get("key", "")))
            if oid.startswith("I"):
                scores[oid] = Organisation(
                    id=oid, name=g.get("key_display_name", ""), cordis_projects=g.get("count", 0)
                )
        for g in works.get("group_by") or []:
            oid = short_id(str(g.get("key", "")))
            if not oid.startswith("I"):
                continue
            org = scores.setdefault(oid, Organisation(id=oid, name=g.get("key_display_name", "")))
            org.papers = g.get("count", 0)
        ranked = sorted(
            scores.values(), key=lambda o: o.cordis_projects * 20 + o.papers, reverse=True
        )[: limit * 5]
        if ranked:
            details = await self._get(
                "/institutions",
                {
                    "filter": "id:" + "|".join(o.id for o in ranked),
                    "per_page": "100",
                    "select": "id,display_name,country_code,type",
                },
            )
            info = {short_id(i["id"]): i for i in details.get("results") or []}
            for org in ranked:
                i = info.get(org.id, {})
                org.country = i.get("country_code") or ""
                org.type = ORG_TYPE.get(i.get("type") or "", "RES")
        ranked = [o for o in ranked if o.country in countries]
        for org in ranked:
            org.widening = org.country in WIDENING_ISO
        return with_widening_quota(ranked, limit)

    async def coordinated_projects(self, text: str, *, limit: int = 25) -> list[CoordinatedProject]:
        """CORDIS Projects matching `text` by filters only (`text.search`, cheaper than search),
        each with its coordinating organisation."""
        year = datetime.now(UTC).year
        words = keywords(text, 5).replace(",", " ")
        body = await self._get(
            "/awards",
            {
                "filter": f"provenance:cordis,start_year:{year - 8}-{year},text.search:{words}",
                "per_page": str(min(limit, 50)),
            },
        )
        projects = []
        for a in body.get("results") or []:
            inst = (a.get("institution_awarded") or [{}])[0] or {}
            affiliation = (a.get("lead_investigator") or {}).get("affiliation") or {}
            projects.append(
                CoordinatedProject(
                    id=str(a.get("funder_award_id") or short_id(a.get("id", ""))),
                    title=a.get("display_name") or "",
                    year=a.get("start_year"),
                    scheme=a.get("funder_scheme") or "",
                    url=a.get("landing_page_url") or "",
                    coordinator=inst.get("display_name") or affiliation.get("name") or "",
                    coordinator_id=short_id(inst.get("id") or "") if inst.get("id") else "",
                    country=inst.get("country_code") or affiliation.get("country") or "",
                )
            )
        return projects

    async def homepages(self, institution_ids: list[str]) -> dict[str, str]:
        """Institution id -> its public website (one filtered request)."""
        if not institution_ids:
            return {}
        body = await self._get(
            "/institutions",
            {
                "filter": "id:" + "|".join(institution_ids[:100]),
                "per_page": "100",
                "select": "id,homepage_url",
            },
        )
        return {short_id(i["id"]): i.get("homepage_url") or ""
                for i in body.get("results") or []}  # fmt: skip
