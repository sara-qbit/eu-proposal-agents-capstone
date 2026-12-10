"""Function tools for the Scientific Excellence and Project Manager agents.

Each tool reads the run's AgentContext from `current_ctx()`, reports progress
through the LangGraph stream writer, and indexes what it fetches into the RAG store.
Fetched text is untrusted data: results are wrapped and labelled as data.
"""

import contextlib
import logging
import uuid
from typing import Literal

from langchain_core.tools import tool
from langgraph.config import get_stream_writer
from langgraph.types import interrupt

from app.agents import project_list as plist
from app.agents.call_brief import brief_text, cached_brief
from app.agents.context import AgentContext, current_ctx
from app.agents.eligibility import evaluate
from app.clients.arxiv import ArxivClient
from app.clients.openalex import (
    OpenAlexClient,
    Organisation,
    keywords,
    paper_keywords,
    shares_keyword,
)
from app.config import MODELS, get_settings
from app.domain.startups import WIDENING_ISO
from app.domain.workspace import Partner
from app.errors import ExternalAPIError
from app.graphs import runtime
from app.rag import DocIn, add_documents
from app.rag import search_knowledge as rag_search

log = logging.getLogger(__name__)
MAX_FULLTEXTS = 10


def _progress(text: str) -> None:
    with contextlib.suppress(Exception):  # outside a graph run (tests) there is no writer
        get_stream_writer()({"type": "progress", "text": text})


def _data(label: str, body: str) -> str:
    return f'<data source="{label}">\n{body}\n</data>'


@tool
async def search_papers(query: str, eu_funded: bool = False) -> str:
    """Find recent, highly cited scientific papers (OpenAlex) on a topic.
    Use for the state of the art, ideas and citations. Set eu_funded to only get EU-funded work."""
    _progress(f"⚛️ Searching OpenAlex papers: {query[:60]}")
    client = OpenAlexClient()
    try:
        focused = paper_keywords(query) or query  # without "recent highly cited papers" (C71)
        topic = await client.resolve_topic(focused)
        papers = await client.search_papers(
            focused, topic_id=topic.id if topic else "", eu_funded=eu_funded
        )
        if not any(shares_keyword(p.title, query) for p in papers):
            # nothing found, or only papers on another topic (C71): fewer keywords, no topic
            shorter = paper_keywords(query, 3)
            if shorter and (topic or shorter != keywords(focused, 5)):
                papers = await client.search_papers(shorter, eu_funded=eu_funded)
    except ExternalAPIError as exc:
        return exc.user_message
    await add_documents(
        [
            DocIn(source="paper", ref=p.id, title=p.title, text=p.abstract or p.title,
                  citation=p.citation(), url=p.url)
            for p in papers
        ]
    )  # fmt: skip
    lines = [f"- {p.citation()} | cited {p.cited_by}x | {p.abstract[:400]}" for p in papers[:8]]
    return _data("OpenAlex papers", "\n".join(lines) or "No papers found.")


@tool
async def find_cordis_projects(query: str) -> str:
    """Find EU-funded CORDIS Projects (via OpenAlex awards) similar to a topic: what the EU
    already funded, by whom (coordinator) and how big. Searches all of CORDIS, so use this tool
    whenever the question is about EU-funded projects or their coordinators, for the state of
    the art and partners."""
    _progress(f"🗂️ Searching CORDIS Projects: {query[:60]}")
    try:
        projects = await OpenAlexClient().find_cordis_projects(query)
    except ExternalAPIError as exc:
        return exc.user_message
    await add_documents(
        [
            DocIn(source="cordis", ref=p.id, title=p.title, url=p.url,
                  text=f"{p.title}. {p.scheme}. Coordinator: {p.coordinator} "
                       f"({p.coordinator_country}). {p.start} to {p.end}. "
                       f"EU contribution {p.amount or 'n/a'} EUR.",
                  citation=f"CORDIS project {p.id}: {p.title} ({p.scheme}, {p.start[:4]})")
            for p in projects
        ]
    )  # fmt: skip
    lines = [
        f"- {p.title} | {p.scheme} | {p.start[:4]}–{p.end[:4]} | coordinator: {p.coordinator} "
        f"({p.coordinator_country}) | {p.url}"
        for p in projects
    ]
    return _data("CORDIS Projects", "\n".join(lines) or "No CORDIS Projects found.")


@tool
async def search_arxiv(query: str) -> str:
    """Find the latest preprints on arXiv (technical and engineering topics only)."""
    if not current_ctx().use_arxiv:
        return "arXiv is only used for technical and engineering calls; use search_papers instead."
    _progress(f"📄 Searching arXiv: {query[:60]}")
    try:
        preprints = await ArxivClient().search(query)
    except ExternalAPIError as exc:
        return exc.user_message
    await add_documents(
        [
            DocIn(source="arxiv", ref=p.id, title=p.title, text=p.summary, citation=p.citation(),
                  url=p.url)
            for p in preprints
        ]
    )  # fmt: skip
    lines = [f"- [{p.id}] {p.citation()} | {p.summary[:300]}" for p in preprints]
    return _data("arXiv preprints", "\n".join(lines) or "No preprints found.")


@tool
async def fetch_arxiv_fulltext(arxiv_ids: list[str], titles: list[str]) -> str:  # noqa: E501
    """Read the full text of arXiv preprints (by id, e.g. 2611.18298) when abstracts are not
    enough. Asks the user for consent first (time and token cost). Max 10 papers per Action."""
    ctx = current_ctx()
    if not ctx.use_arxiv:
        return "arXiv is only used for technical and engineering calls; use search_papers instead."
    client = ArxivClient()
    ids = list(dict.fromkeys(arxiv_ids))[:MAX_FULLTEXTS]
    cached = [i for i in ids if await client.is_cached(i)]
    to_fetch = [i for i in ids if i not in cached]
    approved = ids
    if to_fetch:
        option = MODELS.get(ctx.model or "", MODELS["gpt-6-luna"])
        est_tokens = 2500 * len(ids)  # excerpts we pass on, not the whole papers
        decision = interrupt(
            {
                "type": "arxiv_consent",
                "papers": [
                    {"id": i, "title": (titles[n] if n < len(titles) else i), "cached": i in cached}
                    for n, i in enumerate(ids)
                ],
                "seconds": 3 * len(to_fetch) + 2,
                "tokens": est_tokens,
                "cost_usd": round(est_tokens / 1e6 * option.price_in, 4),
                "model": option.label,
            }
        )
        if not isinstance(decision, dict) or decision.get("action") == "skip":
            return "The user skipped arXiv full texts: use the abstracts only."
        approved = [i for i in decision.get("ids", ids) if i in ids][:MAX_FULLTEXTS]
    out = []
    for arxiv_id in approved:
        _progress(f"📄 Reading arXiv {arxiv_id}")
        try:
            text = await client.fulltext(arxiv_id)
        except ExternalAPIError as exc:
            out.append(f"[{arxiv_id}] {exc.user_message}")
            continue
        await add_documents(
            [DocIn(source="arxiv", ref=arxiv_id, title=f"arXiv {arxiv_id}", text=text,
                   citation=f"arXiv:{arxiv_id}", url=f"https://arxiv.org/abs/{arxiv_id}")]
        )  # fmt: skip
        out.append(f"[{arxiv_id}] {text[:2500]}")
    return _data("arXiv full texts (excerpts)", "\n\n".join(out) or "Nothing fetched.")


@tool
async def search_knowledge(query: str, sources: list[str] | None = None) -> str:  # noqa: E501
    """Search the knowledge base (RAG over PostgreSQL): only what is already stored here, such
    as cached calls, papers, CORDIS Projects an earlier tool call fetched, arXiv texts, the
    consortium's Funded Projects and publications, and its Project list. To find EU-funded
    projects or their coordinators, call find_cordis_projects first: it searches all of CORDIS.
    Optional `sources` filter: call, paper, cordis, arxiv, funded_project, publication,
    project_list."""
    ctx = current_ctx()
    _progress(f"🧠 Searching the knowledge base: {query[:60]}")
    call_id = ctx.target.call.id if ctx.target.call else ""
    hits, _ = await rag_search(query, ctx.workspace_id, sources=sources, call_id=call_id)
    lines = [f"- ({h.source}) {h.citation or h.title}: {h.chunk[:600]}" for h in hits]
    return _data("knowledge base", "\n".join(lines) or "Nothing relevant found.")


@tool
async def remember(fact: str, for_all_calls: bool = False) -> str:
    """Save a decision or preference the user stated (e.g. 'focus on Nordic hospitals',
    'write formally') to long-term memory. It applies to the selected call only, unless
    `for_all_calls` is true (facts about the consortium or the user's general preferences)."""
    ctx = current_ctx()
    call = "" if for_all_calls else ctx.target.id
    await runtime.store().aput(
        ("workspace", ctx.workspace_id, "memories"),
        uuid.uuid4().hex,
        {"fact": fact[:300], "call": call},
    )
    _progress(f"🧠 Remembered: {fact[:60]}")
    return "Saved to memory."


# Bias mitigation (ticket 24, the user's choice): the evidence ranking favours large Western
# organisations (audit: 8.8% Widening vs 22.2% of Horizon Europe beneficiaries), so at least
# WIDENING_QUOTA of the SUGGESTIONS come from Widening countries when the evidence has them.
SUGGESTIONS = 10
WIDENING_QUOTA = 3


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


async def suggest_organisations(
    role: str, client: OpenAlexClient | None = None
) -> list[Organisation]:
    """The organisations `find_organisations` suggests: by evidence, Widening ones marked and
    kept to the quota (the bias audit measures this same list)."""
    ranked = await (client or OpenAlexClient()).find_organisations(role)
    for org in ranked:
        org.widening = org.country in WIDENING_ISO
    return with_widening_quota(ranked, SUGGESTIONS)


@tool
async def find_organisations(role: str) -> str:
    """Find real organisations for an expertise, ranked by evidence (CORDIS Projects and papers on
    the topic) in EU Member States and associated countries, at least 3 of them from Widening
    countries when the evidence has them (marked). Suggestions only. Give 2-4 topic
    keywords as `role`, e.g. "grid flexibility forecasting" (long phrases find nothing)."""
    _progress(f"🏛️ Finding organisations for: {role[:60]}")
    try:
        orgs = await suggest_organisations(role)
    except ExternalAPIError as exc:
        return exc.user_message
    lines = [
        f"- {o.name} ({o.country}) type={o.type} | {o.cordis_projects} CORDIS projects, "
        f"{o.papers} papers on the topic" + (" | Widening country" if o.widening else "")
        for o in orgs
    ]
    return _data("OpenAlex organisations", "\n".join(lines) or "No organisations found.")


@tool
async def check_eligibility(partners: list[dict]) -> str:
    """Check a proposed consortium against the selected call's rules with the rule-based
    Eligibility-Checker. The call's eligibility rules are already loaded: use this tool directly
    for any "is this consortium eligible?" question. Each partner: {country,
    status: MS|AC|OTHER, type: HE|RES|PUB|SME|COMP|NGO, gep: bool}."""
    ctx = current_ctx()
    plist = []
    for i, p in enumerate(partners):
        try:
            plist.append(Partner(id=i + 1, **{k: p[k] for k in p if k in Partner.model_fields}))
        except (TypeError, ValueError):
            return f"Partner {i + 1} is not valid: {p}"
    result = evaluate(ctx.target.rules, plist)
    checks = "; ".join(f"{c.status}: {c.title} — {c.detail}" for c in result.checks)
    return f"Eligible: {result.ok}. {checks}"


@tool
async def read_call_section(
    section: Literal["expected_outcome", "scope", "conditions", "brief"],
) -> str:
    """Read the selected call's exact wording: `expected_outcome`, `scope`, `conditions`, or the
    full `brief`. The brief is already in your context, so use this tool only when you need the
    call's exact words (e.g. to quote it). It is not a search: for papers, EU projects,
    organisations or eligibility, use those tools directly."""
    ctx = current_ctx()
    call = ctx.target.call
    if call is None:
        return "No specific call is selected (general programme rules only)."
    _progress(f"📄 Reading the call: {section.replace('_', ' ')}")
    if section == "brief":
        brief = await cached_brief(call)
        return _data(f"call {call.id} brief", brief_text(brief) if brief else "No brief yet.")
    text = {"expected_outcome": call.expected_outcome, "scope": call.scope,
            "conditions": call.conditions}[section]  # fmt: skip
    return _data(f"call {call.id} {section}", text[:12000] or "Not given in the call text.")


@tool
async def add_to_project_list(
    name: str,
    kind: Literal["funded", "cordis", "project", "regulation"],
    note: str,
) -> str:
    """Add an entry to the consortium's 📚 Project list for the selected call: a funded project,
    a CORDIS project, another project or initiative, or a regulation or act (e.g. the AI Act).
    `note` says how the consortium should take it into account. Use it when the user asks."""
    ctx = current_ctx()
    item = await plist.add_item(
        ctx.workspace_id, ctx.target.id,
        plist.ProjectItem(kind=kind, name=name[:200], note=note[:600], added_by="agent"),
    )  # fmt: skip
    _progress(f"📚 Added to the Project list: {item.name[:60]}")
    return f"Added to the Project list: {item.name}."


SEA_TOOLS = [
    search_papers, find_cordis_projects, search_knowledge, read_call_section,
    add_to_project_list, remember,
]  # fmt: skip
ARXIV_TOOLS = [search_arxiv, fetch_arxiv_fulltext]
PM_TOOLS = [
    find_organisations, find_cordis_projects, search_knowledge, check_eligibility,
    read_call_section, add_to_project_list, remember,
]  # fmt: skip


def sea_tools(ctx: AgentContext) -> list:
    return SEA_TOOLS + (ARXIV_TOOLS if ctx.use_arxiv else [])


async def memories_for(workspace_id: str, call: str | None = None) -> list[dict]:
    """Long-term memories; with `call`, only those for that call or for every call."""
    items = await runtime.store().asearch(("workspace", workspace_id, "memories"), limit=100)
    out = []
    for i in items:
        tag = i.value.get("call", "")
        if call is None or tag in ("", call):
            out.append({"id": i.key, "fact": i.value.get("fact", ""), "call": tag})
    return out[:50]


def llm_ready() -> bool:
    return get_settings().llm_available
