"""Grounding check of cited papers (ticket 24): every paper an Idea cites must exist in OpenAlex.

A citation is checked in this order, cheapest first:
1. a paper an agent tool already fetched (the `documents` table: no request);
2. OpenAlex by DOI (arXiv ids become their arXiv DOI), and the title must match the DOI's work,
   so a real DOI under a made-up title is caught;
3. OpenAlex by title, when the citation has no DOI.
Sources that are not papers (CORDIS Projects, the consortium's own list) are not checked. When
OpenAlex is down the citation stays "unchecked": it is never flagged without evidence.
"""

import logging
import re
from typing import Literal

from pydantic import BaseModel

from app.clients.openalex import STOP, OpenAlexClient
from app.db import repositories as repo
from app.errors import ExternalAPIError

log = logging.getLogger(__name__)

Status = Literal["found", "not_found", "not_a_paper", "unchecked"]
MIN_TITLE_MATCH = 0.6  # share of the title words both titles have (Jaccard)

_NOT_A_PAPER = re.compile(
    r"^\s*(CORDIS\b|Consortium|Project list|Funded Project)|cordis\.europa\.eu", re.I
)
_QUOTED = re.compile(r"[“\"](.{12,}?)[,.]?[”\"]")
_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s,;]+)", re.I)
_ARXIV = re.compile(r"arxiv(?:\.org/abs/|:)\s*(\d{4}\.\d{4,5})", re.I)
_URL = re.compile(r"https?://\S+|\bdoi:\s*\S+|arXiv:\s*\S+", re.I)
_AFTER_YEAR = re.compile(r"\((?:19|20)\d{2}[a-z]?\)\.?\s*(.+)")


class CitationCheck(BaseModel):
    citation: str
    status: Status


def is_paper(citation: str) -> bool:
    return not _NOT_A_PAPER.search(citation)


def cited_doi(citation: str) -> str:
    if m := _ARXIV.search(citation):
        return f"10.48550/arxiv.{m.group(1)}"
    if m := _DOI.search(citation):
        return m.group(1).rstrip(".)]").lower()
    return ""


def cited_title(citation: str) -> str:
    """The title: in quotes (IEEE style), after "(year)." (our format), else the longest part."""
    text = _URL.sub(" ", citation)
    if m := _QUOTED.search(text):
        return m.group(1).strip()
    if m := _AFTER_YEAR.search(text):
        return re.split(r"\.\s|\.$", m.group(1).strip())[0].strip()
    parts = [p.strip() for p in re.split(r"\.\s|,\s|;\s", text)]
    return max(parts, key=lambda p: len(p.split()), default="")


def title_words(title: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) > 2 and w not in STOP}


def same_title(a: str, b: str) -> bool:
    wa, wb = title_words(a), title_words(b)
    return bool(wa and wb) and len(wa & wb) / len(wa | wb) >= MIN_TITLE_MATCH


async def check_citation(citation: str, client: OpenAlexClient) -> Status:
    if not is_paper(citation):
        return "not_a_paper"
    doi, title = cited_doi(citation), cited_title(citation)
    if len(title_words(title)) < 3:
        title = ""  # too short to tell one paper from another
    if not doi and not title:
        return "unchecked"  # nothing to look up: never flagged without evidence
    for stored_citation, stored_title in await repo.fetched_papers(doi, title):
        same_doi = bool(doi) and cited_doi(stored_citation) == doi
        if (same_doi or not doi) and (not title or same_title(title, stored_title)):
            return "found"  # the same DOI with the cited title, or the same title
    try:
        found = await client.work_titles(doi, title)
    except ExternalAPIError as exc:
        log.warning("Citation not checked (%s): %s", exc.user_message, citation[:80])
        return "unchecked"
    if doi:  # the DOI must exist and belong to the cited title (when one is given)
        return (
            "found"
            if found and (not title or any(same_title(title, f) for f in found))
            else "not_found"
        )
    return "found" if any(same_title(title, f) for f in found) else "not_found"


async def check_citations(
    citations: list[str], client: OpenAlexClient | None = None
) -> list[CitationCheck]:
    client = client or OpenAlexClient()
    return [CitationCheck(citation=c, status=await check_citation(c, client)) for c in citations]


async def flag_ideas(result: dict) -> dict:
    """The Ideas result with each idea's `unverified_citations`: the cited papers OpenAlex
    does not have (the Idea card flags them)."""
    client = OpenAlexClient()
    ideas = []
    for idea in result.get("ideas") or []:
        checks = await check_citations(list(idea.get("citations") or []), client)
        missing = [c.citation for c in checks if c.status == "not_found"]
        ideas.append({**idea, "unverified_citations": missing})
    return {**result, "ideas": ideas}
