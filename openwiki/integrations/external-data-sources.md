---
type: integration concept
title: External Data Sources, Models, and Retrieval
description: Documents how Search and agent Actions use the Funding & Tenders Portal, OpenRouter, OpenAlex/CORDIS, arXiv, and PostgreSQL RAG, including source-specific failures, caching, consent, and persistence. Distinguishes whole-Action template preview from degradation within a live source or model path.
tags: [integrations, external-data, caching, retrieval, rag, rate-limits, consent]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-b4f3b0dee4f32d3db940a29b
    resource: repo://backend/src/app/agents/context.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-36a2199b09b094ac4c86fe22
    resource: repo://backend/src/app/clients/arxiv.py
  - id: openwiki-source-8188e61ce9e428cb78ccd979
    resource: repo://backend/src/app/clients/funding_tenders.py
  - id: openwiki-source-5827e049e3f368e3b3628b88
    resource: repo://backend/src/app/clients/http_cache.py
  - id: openwiki-source-1824be4d09b972079cc4b019
    resource: repo://backend/src/app/clients/openalex.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-12649b7ac1f8cf0b5258b731
    resource: repo://backend/src/app/domain/rules_table.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-6ded07fc21ef1795168a844f
    resource: repo://backend/tests/test_portal.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-4dc09bbaca244759f710e7bc
    resource: repo://backend/tests/test_search_and_rules.py
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# External Data Sources, Models, and Retrieval

Backend integrations live at distinct boundaries: HTTP clients parse outside data, agent tools decide when research retrieval is appropriate, PostgreSQL repositories cache responses and persist domain records, and the RAG module indexes retrievable text. The workspace Search action uses the EU Funding & Tenders Portal; the SSE agent Actions also have OpenAlex/CORDIS and arXiv tools, plus knowledge-base search. OpenRouter supplies chat and embeddings, not external project or literature records.

## Entry points and caller paths

`POST /api/workspaces/{workspace_id}/search` calls `run_search`, which fetches current Portal calls and may request closed H2020 topics as learning material if that programme is selected. It filters, scores, evaluates, sorts, and limits results; successful Portal calls are upserted, and the returned cards are indexed to RAG when the live search has LLM functionality enabled. The `/actions/{action}` SSE endpoint instead enters `run_action`: actions build an `AgentContext`, compile/use SEA or PM agent stages with tool lists, and stream progress, tool results, interrupts, and completion. SEA can search OpenAlex papers and CORDIS awards, and search RAG; PM can find organisations and CORDIS awards, and search RAG. The SEA graphs bind the arXiv tools, but each tool checks the context gate and returns a restriction message rather than querying arXiv when the target is not eligible. These are agent-tool paths, not direct OpenAlex/arXiv search API endpoints. An agent tool's source results are returned as tool content to the model; successful paper, CORDIS, and arXiv retrieval also indexes documents in RAG, while organisation suggestions are only returned. Source results are not automatically written into the Workspace's structured `agent_data`: completed Action results are applied there, and the public Action result exposes that data while excluding pending-run metadata. Graph conversation/checkpoint state and the shared cache/RAG store have their own persistence lifecycles.

When a workspace action constructs context, it may resolve an OpenAlex topic for a Horizon target outside clusters 4/5 to identify its field. `arxiv_gate` enables arXiv for DIGITAL, CEF calls with DIGITAL in their ID, Horizon clusters 4/5, or a topic field in the configured technical disciplines. The resulting `use_arxiv` flag is checked by both arXiv tools. If topic resolution fails, the field is empty and the deterministic call rules still apply. An agent Action runs only when an OpenRouter key is configured; otherwise it emits a preview event and uses template-derived results without invoking its live agent stages or research tools. That whole-Action preview is distinct from a live Action in which an individual external source fails and its tool reports a safe source error while the agent can continue.

<!-- openwiki: mermaid parse failed and this diagram was converted to a text fence so it does not break rendering. Fix the diagram source and restore the mermaid fence. Parser error: Heuristic: a semicolon inside a label breaks rendering; rephrase the label. -->
```text
flowchart TD
    Request["Workspace request"] --> Kind{"Search API or Action?"}
    Kind -->|Search API| Portal["Fetch Portal calls"]
    Portal --> PortalOK{"Portal available?"}
    PortalOK -->|No| Examples["Filter example calls and mark fallback"]
    PortalOK -->|Yes| LLMSearch{"LLM key and source path available?"}
    LLMSearch -->|No| Keywords["Keyword-only ranking"]
    LLMSearch -->|Yes| Semantic["Embedding ranking and optional explanations"]
    Kind -->|Action| Key{"OpenRouter key configured?"}
    Key -->|No| Preview["Template preview without live research tools"]
    Key -->|Yes| Live["Run live agent stage and tools"]
    Live --> ToolFail{"External tool source failed?"}
    ToolFail -->|Yes| ToolText["Return safe tool message; agent may continue"]
    ToolFail -->|No| ToolData["Return retrieved source data"]
```

*Search has Portal-example and keyword-ranking fallbacks; Actions use template preview only when model access is unavailable, while source errors inside live tools are handled locally.*

## Funding & Tenders Portal

`FundingTendersClient` builds Portal search requests and converts indexed metadata into domain `Call` records. It requests English results in pages of 100 and scans at most eight pages. It recognizes Horizon Europe, Digital Europe, CEF, and H2020 programme IDs; current-call queries select open or forthcoming Horizon Europe, Digital Europe, and CEF topics. H2020 is a separate, one-page matching query used as closed-call learning material.

The parser derives status from opening and deadline dates rather than trusting the Portal status flag. Records without an identifier, recognized programme, or usable expected-outcome/scope description are omitted. Topic descriptions are split at headings, HTML is converted to text, and expected outcomes, scope, conditions, dates, and budget are mapped into `Call`. Parsing is therefore a boundary where incomplete or unfamiliar upstream metadata may omit a topic or leave fields empty.

Portal POST responses are cached in PostgreSQL for 24 hours. The cache key hashes method, URL, and serialized request data; the request sends the configured `sedia_api_key` as `apiKey`. `CLOSED_TTL` is declared but not used by the request path: closed H2020 pages also use the 24-hour `_search_page` cache. `portal_topic_url` exists in settings, but the client searches and parses indexed metadata rather than fetching topicDetails.

After a successful fetch, `run_search` persists calls by ID. The repository retains a call embedding only if its matching-text hash is unchanged; changed matching text clears that vector. Search computes embeddings/similarities and indexes returned call cards only when the OpenRouter key is configured and the Portal fetch is live. On Portal outage, it substitutes copied example calls, marks the response `fallback: true`, skips live-call persistence and semantic scoring/indexing, and filters examples by keyword overlap with example scores. This source fallback remains distinct from keyword-only Search preview when the Portal is up but no OpenRouter key is configured.

## OpenAlex and CORDIS

`OpenAlexClient` resolves topics, searches recent papers, finds CORDIS-provenance award records, and ranks organisations from grouped award and paper counts. Paper search uses recent articles, a resolved topic when available (or title/abstract terms otherwise), and can constrain to the European Commission funder. Abstracts are rebuilt from OpenAlex's inverted index. Award search maps funding, dates, coordinator, URL, and outputs into project records. Organisation search tries four then two keywords, combines CORDIS-project and paper counts (with CORDIS weighted more heavily), fetches institution details, and filters by country.

The caller tools are `search_papers`, `find_cordis_projects`, and `find_organisations`; they return source-labelled, linked/cited results to the agent. The paper and CORDIS tools add fetched records to RAG. Organisation suggestions are returned to PM without being indexed. Topic resolution in `make_context` is a separate OpenAlex request used in the arXiv gate. OpenAlex JSON responses use `cached_get` with a 30-day TTL. If an OpenAlex request raises `ExternalAPIError`, the tool returns the user-safe message instead of propagating that integration error as an API failure.

## arXiv search and consent-gated full text

`ArxivClient.search` queries the Atom API: it reduces the query to at most eight words longer than two characters, combines them as `abs:` terms, and caps the result count at 25. Feed parsing creates typed preprint records with title, summary, authors, year, ID, and abstract URL. SEA's `search_arxiv` tool checks the context gate, catches upstream errors as a tool result, and indexes the returned summaries as `arxiv` documents.

Full text is a separate, gated tool call. `fetch_arxiv_fulltext` deduplicates and caps IDs at ten. It checks which full texts already have a fresh cache entry; if any requested text is uncached, it raises a LangGraph interrupt with paper IDs/titles, estimated wait, excerpt token count, estimated cost, and model. A skip decision fetches nothing; otherwise only approved IDs (from the requested list) are processed. Fully cached requests do not interrupt. Each fetched text is indexed with an arXiv citation and URL, while the agent receives excerpts capped at 2,500 characters per item. Per-paper `ExternalAPIError` is included in that tool's output and does not abort other IDs. The interrupt is persisted as pending workspace action state; the `/runs/{thread_id}/resume` endpoint resumes the paused stage with the user's decision. This consent prompt applies to uncached full-text retrieval, not ordinary abstract search.

The client caches search responses for seven days and extracted full text for 90 days. Cache misses pass through `_polite_get`, which serializes requests and spaces them at least three seconds apart, even after failures. The lock and timing state are process-local, not a cluster-wide rate limit. Malformed Atom XML is translated to `ExternalAPIError`; HTTP failures receive the same application error type.

## OpenRouter: model and embedding boundary

`config.py` defines the allowed model selector and default, maps application keys to OpenRouter model IDs and prices, and configures the OpenRouter base URL and API key. `llm.py` uses the OpenAI-compatible `ChatOpenAI` and `OpenAIEmbeddings` clients with that base URL. Structured agent/search calls use schema-constrained output; `embed_texts` supplies vectors to call scoring and RAG. The OpenRouter API key is also the `llm_available` switch: missing key routes agent Actions to whole-Action template preview and triggers keyword-only ranking in Search when the Portal responds successfully. OpenRouter failures are converted to `ExternalAPIError`; the error boundary differs by caller. In Search, embedding failure disables semantic scoring and falls through to keyword ranking with a notice, while failure generating optional explanations only adds a notice after cards have been ranked. In a live Action, an uncaught model or structured-output error reaches `safe_stream` as an SSE error; that does not convert the run to template preview. Failures in optional RAG embedding/vector search are logged and skipped, preserving keyword retrieval.

Model usage is accumulated and persisted by the agent action/search paths. The token costs for chat use configured per-model rates; embedding cost uses its configured rate and an approximate token count. OpenRouter credentials are distinct from SEDIA and OpenAlex keys and are not returned in model metadata. Configure secrets in backend environment/settings, never in client requests or published logs.

## Shared response cache and persistent data

The `api_cache` PostgreSQL table stores JSONB bodies keyed by a SHA-256 digest of HTTP method, URL, and serialized payload. `cache_get` enforces the caller's maximum age; `cache_put` upserts the body and refreshes `fetched_at`. This cache is shared by application processes using the database. `cached_get` supports JSON and text, includes OpenAlex credentials only in the outgoing request and not in the cache key, and translates HTTP/decoding failures into `ExternalAPIError`. Portal uses its POST path and arXiv calls repository cache primitives directly, with their own parameters and policies. A cache hit avoids an upstream request but does not itself create domain records or guarantee RAG indexing.

Retrieved material and cached responses have different persistence roles: Portal `Call` rows live in the calls table; response bodies live in `api_cache`; documents and chunks live in `documents`; call rules and embeddings have their own repositories/tables. Do not infer that every cached response is indexed or that every RAG document is workspace-private.

## RAG indexing, visibility, and retrieval

`rag.py` accepts labelled `DocIn` records for calls, papers, arXiv texts, CORDIS, funded projects, and publications. Long text is split into chunks of at most 3,200 characters with 400-character overlap. `add_documents` inserts chunks with a content hash over source, reference, and chunk; uniqueness is scoped by workspace ID, so repeat insertion for the same scope/content does not create duplicate chunks. New rows are embedded in batches only when the OpenRouter LLM connection is available. Embedding errors are logged and skipped, leaving those documents searchable by full text.

`search_knowledge` first retrieves the top 20 PostgreSQL English full-text matches and, when LLM is available, up to 20 pgvector matches; it merges ranks using reciprocal rank fusion and returns the top `k` hits. Queries include documents global to the workspace (`workspace_id = ''`) and documents for the current workspace; an optional source filter narrows the search. Thus shared call/paper/CORDIS documents may be visible across workspaces, while workspace-scoped funded-project/publication content is not exposed to another workspace. SEA and PM expose the `search_knowledge` tool; it returns citations and chunk excerpts, it does not itself call an external source.

Portal search indexes selected returned call cards only when the search run has live LLM scoring enabled. OpenAlex paper and CORDIS retrieval tools index their results; arXiv search indexes summaries and the separately consented full-text tool indexes full text. Organisations are not indexed. These caller choices, not the RAG store, determine what external material enters the knowledge base.

## Failure behavior and operations

Portal and OpenAlex HTTP/JSON errors become `ExternalAPIError`, an `AppError` with status 502, source, user-safe message, and diagnostic detail; arXiv also translates malformed XML. The FastAPI handler serializes application errors as a code and user-safe message while logging details. Integration tools for OpenAlex/arXiv generally catch source errors and return the safe message in tool content. In Search, Portal errors are caught earlier: filtered example calls are returned with `fallback: true` and a notice; they are not persisted or semantically scored. If the Portal is available but OpenRouter is not, Search returns keyword-ranked calls with a preview notice. Embedding or generated explanation failures can also degrade independently. RAG tolerates embedding errors by retaining keyword-searchable documents.

`SEDIA_API_KEY` defaults to `SEDIA`; `PORTAL_SEARCH_URL` and `PORTAL_TOPIC_URL` have defaults, though topic details are not fetched in the present client. `OPENALEX_API_KEY` is optional. `OPENROUTER_API_KEY` enables model use, and `OPENROUTER_BASE_URL` selects its OpenAI-compatible endpoint. The arXiv three-second delay only coordinates requests in one process, so multiple workers can exceed a global service policy unless deployment adds shared coordination.

## Focused tests and safe changes

`backend/tests/test_portal.py` covers Portal metadata parsing/date-derived status, HTML and description helpers, cached pagination, and upstream errors. `backend/tests/test_search_and_rules.py` verifies Search's example-call fallback, keyword-only Search preview, and live embedding-ranking behavior. `backend/tests/test_preview.py` checks whole-Action template preview events and representative results. `backend/tests/test_v02_backend.py` covers the deterministic arXiv gate, OpenAlex mapping/ranking helpers, Atom parsing, RAG chunking/deduplication/workspace visibility, and agent tool/graph behavior. The current focused tests do not exercise the arXiv full-text consent/resume path end-to-end; add caller, cache, source-failure, and consent/resume coverage when changing it.

When adding or modifying a source, keep transport and parsing in a client, make cache freshness and secret handling explicit, translate upstream errors consistently, and decide independently which domain records and RAG documents to persist. Wire the tool into the relevant SEA/PM tool list and context gates deliberately; user-consent requirements belong at the call site before a costly or expansive fetch. Test the actual action/caller path rather than inferring availability from a client class alone. See [Agent Runtime](../architecture/agent-runtime.md), [Workspace and Persistence](../concepts/workspace-and-persistence.md), [Configuration and Runtime](../operations/configuration-and-runtime.md), and [Agent Actions and Proposal Drafting](../workflows/agent-actions-and-proposal-drafting.md).
