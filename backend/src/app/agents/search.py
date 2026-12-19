"""Search Agent 🔭: a fixed pipeline: fetch → filter → score → 'why it fits'."""

import logging
import re

from pydantic import BaseModel, Field

from app.agents.call_rules import cached_rules_for
from app.agents.eligibility import evaluate
from app.clients.funding_tenders import FundingTendersClient
from app.config import get_settings
from app.db import repositories as repo
from app.domain.calls import ACTION_FULL, Call
from app.domain.rules_table import EXAMPLE_CALLS, EXAMPLE_SCORES
from app.domain.workspace import Workspace
from app.errors import AppError, ExternalAPIError
from app.llm import Usage, embed_texts, structured_call, track_fallbacks
from app.prompts import data_block, render
from app.rag import DocIn, add_documents

log = logging.getLogger(__name__)
TOP_N = 20
WHY_N = 10
SEMANTIC_WEIGHT, KEYWORD_WEIGHT = 0.7, 0.3
STOPWORDS = set(
    [
        "the",
        "and",
        "for",
        "with",
        "from",
        "that",
        "this",
        "into",
        "our",
        "are",
        "was",
        "were",
        "have",
        "has",
        "can",
        "will",
        "your",
        "you",
        "of",
        "to",
        "in",
        "on",
        "a",
        "an",
        "by",
        "or",
        "as",
        "at",
        "be",
        "is",
        "it",
        "its",
        "we",
        "us",
        "new",
        "using",
        "use",
        "based",
    ]
)


class Eligibility(BaseModel):
    ok: bool
    closed: bool
    issue: str = ""


class CallCard(BaseModel):
    call: Call
    score: int | None
    why: str = ""
    shared_keywords: list[str] = Field(default_factory=list)
    eligibility: Eligibility
    saved: bool = False


class SearchResponse(BaseModel):
    cards: list[CallCard]
    total: int
    fallback: bool = False
    notice: str = ""
    usage: Usage = Field(default_factory=Usage)


class WhyItem(BaseModel):
    call_id: str
    why: str


class WhyList(BaseModel):
    items: list[WhyItem]


def query_words(text: str) -> list[str]:
    words = [w for w in re.split(r"[\s,;.:()/]+", text.lower()) if len(w) > 1]
    return [w for w in dict.fromkeys(words) if w not in STOPWORDS]


def keyword_overlap(words: list[str], call: Call) -> tuple[float, list[str]]:
    if not words:
        return 0.0, []
    hay = call.text_for_matching().lower()
    shared = [w for w in words if w in hay]
    return min(1.0, len(shared) / max(3, len(words) * 0.6)), shared


def semantic_norm(similarity: float) -> float:
    """Map cosine similarity (text-embedding-3-small: ~0.1 unrelated, ~0.6 close) to 0..1."""
    return max(0.0, min(1.0, (similarity - 0.15) / 0.45))


def passes_filters(call: Call, ws: Workspace) -> bool:
    s = ws.search
    ticked = [p for p, on in s.progs.items() if on]
    if ticked and call.programme not in ticked:
        return False
    if call.action_type in ACTION_FULL and not s.types.get(call.action_type, True):
        return False
    return not (s.cluster != "all" and call.cluster != s.cluster)


async def ensure_call_embeddings(calls: list[Call]) -> Usage:
    usage = Usage()
    missing = await repo.calls_without_embedding([c.id for c in calls])
    for i in range(0, len(missing), 100):
        batch = missing[i : i + 100]
        vectors, u = await embed_texts([c.text_for_matching() for c in batch])
        usage.add(u)
        await repo.set_call_embeddings(list(zip([c.id for c in batch], vectors, strict=True)))
    return usage


async def _why_it_fits(idea: str, cards: list[CallCard], model_key: str | None) -> Usage:
    if not cards:
        return Usage()
    calls_text = "\n\n".join(
        f"call_id: {c.call.id}\nTitle: {c.call.title}\n"
        f"Expected Outcome: {c.call.expected_outcome[:1200]}\nScope: {c.call.scope[:1200]}"
        for c in cards
    )
    result, usage = await structured_call(
        WhyList,
        render("search_why"),
        data_block("idea and expertise", idea) + "\n\n" + data_block("calls", calls_text),
        model_key=model_key,
    )
    by_id = {item.call_id: item.why for item in result.items}
    for card in cards:
        card.why = by_id.get(card.call.id, card.why)
    return usage


def call_documents(call: Call) -> list[DocIn]:
    """A call's Expected Outcome, Scope and conditions as RAG documents (one per section)."""
    cite = f"EU Funding & Tenders Portal, topic {call.id}: {call.title}"
    sections = [("Expected Outcome", call.expected_outcome), ("Scope", call.scope),
                ("Conditions", call.conditions[:6000])]  # fmt: skip
    return [
        DocIn(
            source="call",
            ref=call.id,
            title=f"{call.title} — {name}",
            text=text,
            citation=cite,
            url=call.url,
        )  # fmt: skip
        for name, text in sections
        if text.strip()
    ]


async def index_calls(calls: list[Call]) -> Usage:
    docs = [d for c in calls for d in call_documents(c)]
    return await add_documents(docs) if docs else Usage()


async def fetch_calls(ws: Workspace, client: FundingTendersClient) -> tuple[list[Call], bool, str]:
    """Live Portal calls (+ closed H2020 when ticked); example calls when the Portal is down."""
    try:
        calls = await client.current_calls()
        if ws.search.progs.get("H2020"):
            idea = f"{ws.search.query} {ws.search.extra}"
            calls += await client.closed_h2020_calls(" ".join(query_words(idea)[:8]))
        return calls, False, ""
    except ExternalAPIError as exc:
        log.warning("Portal unavailable: %s", exc.detail)
        return [c.model_copy(deep=True) for c in EXAMPLE_CALLS], True, exc.user_message


async def run_search(
    ws: Workspace, model_key: str | None, client: FundingTendersClient | None = None
) -> SearchResponse:
    client = client or FundingTendersClient()
    usage = Usage()
    calls, fallback, notice = await fetch_calls(ws, client)
    if not fallback:
        await repo.upsert_calls(calls)
    calls = [c for c in calls if passes_filters(c, ws)]

    idea = f"{ws.search.query}\n{ws.search.extra}".strip()
    words = query_words(idea)
    llm_on = get_settings().llm_available and not fallback
    similarities: dict[str, float] = {}
    if idea and llm_on:
        try:
            usage.add(await ensure_call_embeddings(calls))
            [qvec], u = await embed_texts([idea])
            usage.add(u)
            similarities = await repo.call_similarities([c.id for c in calls], qvec)
        except AppError as exc:
            log.warning("Search: embeddings failed: %s", exc.detail or exc.user_message)
            notice = notice or exc.user_message
            llm_on = False

    cards: list[CallCard] = []
    for call in calls:
        kw, shared = keyword_overlap(words, call)
        if fallback:
            if words and not shared:
                continue
            score: int | None = EXAMPLE_SCORES.get(call.id)
        elif not idea:
            score = None
        elif llm_on:
            sem = semantic_norm(similarities.get(call.id, 0.0))
            score = round(100 * (SEMANTIC_WEIGHT * sem + KEYWORD_WEIGHT * kw))
        else:
            score = round(100 * kw)
        result = evaluate(await cached_rules_for(call), ws.partners)
        cards.append(
            CallCard(
                call=call,
                score=score,
                why=call.why,
                shared_keywords=shared[:8],
                eligibility=Eligibility(ok=result.ok, closed=result.closed, issue=result.issue),
                saved=bool(ws.saved.get(call.id)),
            )
        )
    if ws.search.only_eligible:
        cards = [c for c in cards if c.eligibility.ok]

    if idea:
        cards.sort(key=lambda c: (c.score or 0, c.call.status != "Closed"), reverse=True)
    else:
        cards.sort(key=lambda c: (c.call.status == "Closed", c.call.deadline or c.call.id))
    total = len(cards)
    cards = cards[:TOP_N]

    if not fallback and llm_on:
        usage.add(await index_calls([c.call for c in cards]))
    if idea and llm_on:
        try:
            with track_fallbacks() as fallbacks:
                usage.add(await _why_it_fits(idea, cards[:WHY_N], model_key))
            notice = notice or fallbacks.notice
        except AppError as exc:  # the ranking stands; only the explanations are missing
            log.warning("Search: why it fits failed: %s", exc.detail or exc.user_message)
            notice = notice or exc.user_message
    for card in cards:
        if not card.why and card.shared_keywords:
            card.why = "Shared keywords: " + ", ".join(card.shared_keywords) + "."
    if not get_settings().llm_available and not fallback:
        notice = notice or "Preview mode: calls are ranked by keywords only (no AI connection)."
    return SearchResponse(cards=cards, total=total, fallback=fallback, notice=notice, usage=usage)
