---
type: integration concept
title: External Data Sources
description: Traces how Search, agent Actions, and startup matching use the Funding & Tenders Portal, OpenRouter, OpenAlex, arXiv, and CORDIS, including their cache and persistence boundaries. Explains source-specific degradation, consent-gated retrieval, and the separate bulk CORDIS participant dataset.
tags: [integrations, external-data, caching, retrieval, rag, rate-limits, consent]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-b4f3b0dee4f32d3db940a29b
    resource: repo://backend/src/app/agents/context.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-cc35cae79a8a25324d90eee8
    resource: repo://backend/src/app/agents/startup_matches.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-dd1589e29b5baccc38a895e2
    resource: repo://backend/src/app/api/startups.py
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
  - id: openwiki-source-a6e664d0583164291f666bc0
    resource: repo://backend/src/app/db/cordis.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-12649b7ac1f8cf0b5258b731
    resource: repo://backend/src/app/domain/rules_table.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-794db0b6e734a88c2daf0260
    resource: repo://backend/src/app/import_cordis.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-a94c890f49af6c006888b518
    resource: repo://backend/tests/test_call_scope.py
  - id: openwiki-source-6ded07fc21ef1795168a844f
    resource: repo://backend/tests/test_portal.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-4dc09bbaca244759f710e7bc
    resource: repo://backend/tests/test_search_and_rules.py
  - id: openwiki-source-d4ec0400eabfefcac2eb6eca
    resource: repo://backend/tests/test_startup_knowledge.py
  - id: openwiki-source-2559ac7a0986deb6cc3324c0
    resource: repo://backend/tests/test_startup_matches.py
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# External Data Sources

The integrations are separated by responsibility: HTTP clients fetch and parse external data, Search and agent tools decide when to call them, PostgreSQL repositories own shared caches and structured records, and RAG stores searchable text. Workspace Search retrieves calls from the EU Funding & Tenders Portal. SSE agent Actions can retrieve OpenAlex papers and CORDIS awards, and use arXiv and knowledge-base tools where their run context permits. The separate startup-matching Action also queries the Portal and OpenAlex's CORDIS-provenance awards; bulk CORDIS participant data supplements its SME contribution estimate. OpenRouter is the chat and embedding boundary, not a source of project or literature records.

## Entry points and caller paths

`POST /api/workspaces/{workspace_id}/search` calls `run_search`. It fetches Portal calls, optionally includes matching closed H2020 topics as learning material, filters and ranks results, evaluates eligibility, and stores a compact `last_search` reference in workspace `agent_data`. Successful Portal calls are upserted into the calls table. The returned top cards are indexed into RAG only for a live search with LLM functionality enabled. This API does not expose OpenAlex or arXiv search as direct endpoints.

The `/actions/{action}` SSE endpoint calls `run_action`, which constructs an `AgentContext` and executes the requested SEA or PM stage pipeline. SEA tools include OpenAlex paper search, CORDIS award search, and RAG search; PM can search CORDIS, find organisations, and search RAG. The SEA graph binds arXiv tools, which check `AgentContext.use_arxiv` before making arXiv requests. Retrieved source text is returned as tool content to the agent. OpenAlex papers, CORDIS projects, and arXiv abstracts/full texts are also indexed in RAG; organisation suggestions are returned but not indexed. Research-tool retrieval does not itself update structured Workspace `agent_data`: completed stage results do that separately. The workspace data, API response cache, graph checkpoint state, and RAG documents are distinct persistence domains.

The startup page's `POST /api/startups/matches` calls `find_matches` for the signed-in user's saved profile. Its graph guard runs before Portal or OpenAlex requests; a refused profile stops before source requests, while an unavailable guard allows ranking without AI explanations. `rank_calls` fetches open/forthcoming Portal calls, upserts them, and uses keyword ranking or hybrid call embeddings. A Portal failure uses example calls and the graph continues. The next stage queries OpenAlex awards with CORDIS provenance for up to three short profile queries, aggregates matching consortium-project coordinators, then optionally fetches public institution homepages. An allowlist and shared tool-call budget bound the Portal, embedding, award, and institution requests. The result is saved as the user's startup matches, not Workspace `agent_data`.

The same startup stage calculates typical SME contribution from an independently imported CORDIS participant table. OpenAlex supplies project-level totals and coordinators, but not participant contributions; the database table is built from CORDIS Horizon Europe and H2020 `organization.csv` files. If the data is absent, the match remains available with an explanatory missing-data note; if loaded, only positive EC contributions for SME participants in matching consortium projects contribute. The importer replaces the rows transactionally when refreshed and supports an `--if-empty` first-start mode.


When building context, `make_context` may resolve an OpenAlex topic for a Horizon call outside clusters 4 and 5. A failed topic lookup leaves the topic field empty; deterministic `arxiv_gate` rules still allow DIGITAL, CEF calls whose ID contains DIGITAL, and Horizon clusters 4/5, or a topic field in the configured technical disciplines. The tools check the resulting flag before source access.

If no OpenRouter key is configured, `run_action` executes template-based preview for the whole requested Action, saves the generated Workspace data, and returns a preview-marked result without running live agent stages or research tools. That differs from an individual source tool failing during a live Action: the tool generally returns a user-safe error as tool content and the agent may continue. A model failure in a live run is also not a request to switch to template preview; configured model fallback may be attempted, and an error is streamed if the run still fails.

<!-- openwiki: mermaid parse failed and this diagram was converted to a text fence so it does not break rendering. Fix the diagram source and restore the mermaid fence. Parser error: Heuristic: a semicolon inside a label breaks rendering; rephrase the label. -->
```text
flowchart TD
    Req["Request"] --> Kind{"Search, agent Action, or startup matches?"}
    Kind -->|"Search"| Portal["Fetch Portal calls"]
    Portal --> PortalUp{"Portal succeeded?"}
    PortalUp -->|"No"| Examples["Filter example calls and mark fallback"]
    PortalUp -->|"Yes"| ModelOn{"OpenRouter configured?"}
    ModelOn -->|"No"| Keywords["Keyword ranking"]
    ModelOn -->|"Yes"| Semantic["Embedding ranking and optional explanations"]
    Kind -->|"Agent Action"| Key{"OpenRouter configured?"}
    Key -->|"No"| Preview["Template preview without live research tools"]
    Key -->|"Yes"| Live["Run live agent stage and tools"]
    Live --> ToolFail{"A source tool failed?"}
    ToolFail -->|"Yes"| ToolMessage["Return safe tool content; agent may continue"]
    ToolFail -->|"No"| ToolData["Return retrieved source data"]
    Kind -->|"Startup matches"| Guard["Check saved profile"]
    Guard -->|"Allowed or guard unavailable"| StartupPortal["Rank current Portal calls"]
    StartupPortal --> StartupFallback{"Portal succeeded?"}
    StartupFallback -->|"No"| StartupExamples["Use example calls"]
    StartupFallback -->|"Yes"| Awards["Search OpenAlex CORDIS awards"]
    StartupExamples --> Awards
    Awards --> Participants["Estimate SME contribution from imported CORDIS data"]
```

*Search has Portal-example and keyword-ranking fallbacks; Actions use whole-Action preview only when model access is unavailable, while source failures inside live tools are handled locally.*

## Funding & Tenders Portal

`FundingTendersClient` searches indexed Portal metadata and maps it to domain `Call` records. Current-call queries request English results in pages of 100 and scan at most eight pages for open or forthcoming Horizon Europe, Digital Europe, and CEF topics. H2020 is a separate matching query, limited to one page and at most 30 returned calls, used as closed-call learning material when H2020 is selected.

The parser derives status from opening and deadline dates rather than trusting the Portal's status field. It recognizes programme IDs for Horizon Europe, Digital Europe, CEF, and H2020; extracts expected outcome, scope/objective, conditions, budget, TRL text, and other metadata; and converts description HTML to text. Results without an identifier or recognized programme are unusable. The search loop also omits results without an expected-outcome or scope description. Consequently, incomplete or unfamiliar indexed records can disappear rather than being presented as complete calls. Although `portal_topic_url` is configured, this client does not fetch topicDetails to repair missing indexed descriptions.

Portal POST responses are cached in PostgreSQL for 24 hours. The request includes the configured `sedia_api_key` as `apiKey`; the cache key hashes method, URL, and request payload, including the request parameters used by this path. `CLOSED_TTL` is declared but not used: closed H2020 search pages go through the same 24-hour `_search_page` cache.

After a successful fetch, `run_search` upserts calls by ID. A call embedding is retained only when its matching-text hash is unchanged; changed matching text clears the old vector. When live semantic Search is enabled, missing call vectors and the query vector are embedded, similarities contribute to the score, and the selected cards are indexed in RAG. On Portal `ExternalAPIError`, Search instead copies example calls, marks the response `fallback: true`, filters examples by keyword overlap, and uses example scores; it skips live-call upserts, semantic scoring, and indexing. If Portal is available but OpenRouter is not, Search ranks by keywords instead. These two Search degradations are separate from agent Action preview.

## OpenAlex and CORDIS

`OpenAlexClient` resolves topics, searches recent papers, finds CORDIS-provenance award records, and ranks organisations using grouped award and paper counts. Paper search selects recent articles, uses a resolved topic when available or title/abstract terms otherwise, and can constrain results to the European Commission funder. Abstracts are rebuilt from OpenAlex's inverted index. Award search maps funding, dates, coordinator, URL, and outputs into project records. Organisation search tries four and then two keywords, combines CORDIS counts weighted more heavily than paper counts, fetches institution details, and filters to the configured eligible-country set.

The caller tools are `search_papers`, `find_cordis_projects`, and `find_organisations`. They return source-labelled, linked or cited results to the agent. Paper and CORDIS tools index fetched records into RAG; organisation suggestions are not indexed. Topic resolution in `make_context` is a separate OpenAlex request used by the arXiv eligibility gate. OpenAlex JSON responses use `cached_get` with a 30-day TTL. If an OpenAlex request raises `ExternalAPIError`, the agent tool returns its safe message as tool content instead of propagating the integration failure as an API error. Startup matching uses the same OpenAlex client differently: it queries up to three short profile-derived CORDIS award filters, groups projects by coordinator, excludes single-beneficiary schemes from consortium recommendations, and can request homepages for the selected institutions. A source error produces a notice and preserves coordinators found before the error; an institution lookup failure does not erase the project evidence.


## arXiv search and consent-gated full text

`ArxivClient.search` queries the Atom API. It reduces the query to at most eight words longer than two characters, combines them as `abs:` terms, and caps results at 25. Feed parsing produces preprint records with title, summary, authors, year, ID, and abstract URL. The `search_arxiv` tool checks `use_arxiv`, catches upstream errors as tool content, and indexes returned summaries as `arxiv` documents.

Full-text retrieval is a separate tool call. `fetch_arxiv_fulltext` deduplicates requested IDs and caps the list at ten. It checks freshness for each requested full-text cache entry; if any are uncached it interrupts the graph with paper IDs/titles, cache status, estimated wait, excerpt-token count, estimated cost, and model. A skip decision fetches nothing. Otherwise, only approved IDs that were in the original request are processed. If all requested full texts are cached, it does not interrupt. Per-paper `ExternalAPIError` is returned for that item while other approved IDs continue. Successful texts are cached, indexed with citation/URL metadata, and returned to the agent as excerpts capped at 2,500 characters per item.

The interrupt pauses the Action stage. The pending action, stage, model, parameters, and target are saved to workspace agent data; the resume endpoint resumes the graph with the user's decision. Resume refuses a missing pending run or one attached to a different selected call. Pending metadata is excluded from the public `agent_data` response. This consent boundary applies to uncached full-text retrieval, not ordinary abstract search.

The arXiv client caches Atom responses for seven days and extracted HTML full text for 90 days. Cache misses pass through `_polite_get`, which serializes requests and spaces them at least three seconds apart, including after request failures. The async lock and timing state are process-local, not a cluster-wide rate limit. HTTP failures and malformed Atom XML are translated to `ExternalAPIError`.

```mermaid
sequenceDiagram
    participant Agent as SEA agent
    participant Tool as Full-text tool
    participant Cache as PostgreSQL cache
    participant User as User and resume endpoint
    participant Arxiv as arXiv
    Agent->>Tool: Request paper IDs
    Tool->>Cache: Check fresh full-text entries
    alt Every text is cached
        Tool->>Cache: Read requested texts
        Tool-->>Agent: Return indexed excerpts
    else At least one text is uncached
        Tool-->>User: Interrupt for consent
        User->>Tool: Resume with skip or approved IDs
        alt User skips
            Tool-->>Agent: Abstracts only notice
        else IDs approved
            Tool->>Arxiv: Fetch approved IDs
            Arxiv-->>Tool: Full text or per-paper error
            Tool->>Cache: Cache successful texts
            Tool-->>Agent: Return excerpts and errors
        end
    end
```

*Only an Action with an uncached requested full text pauses for consent; the saved graph run can resume with a skip or a restricted set of requested IDs.*

## OpenRouter: model and embedding boundary

`config.py` defines the allowed model selector and default, maps application model keys to OpenRouter model IDs and prices, and configures the OpenRouter base URL and API key. `llm.py` uses OpenAI-compatible `ChatOpenAI` and `OpenAIEmbeddings` clients. Structured calls provide schema-constrained output; `embed_texts` supplies vectors for call scoring and RAG. The OpenRouter API key is also the `llm_available` switch: missing key routes Actions to whole-Action template preview and Search to keyword ranking when Portal is available.

OpenRouter API failures become `ExternalAPIError`; malformed structured output has its own `LLMOutputError`. Model calls can retry passing failures on the same model before trying configured fallback models for model/provider failures or unusable fallback answers. The selected model's unusable structured answer is not automatically passed on. Fallback behavior and error handling depend on the caller: Search embedding failure disables semantic scoring and falls through to keyword ranking with a notice; optional explanation failure leaves ranked cards and adds a notice; RAG skips failed embedding/vector search and keeps full-text retrieval. A live Action can emit an SSE error if model execution ultimately fails; it does not silently become template preview.

Usage is accumulated and persisted by Action and Search paths. Chat usage uses configured per-model token prices when a provider does not report actual cost; embedding cost uses its configured rate and approximate token count. OpenRouter credentials are distinct from SEDIA and OpenAlex keys and are not returned in model metadata. Configure secrets in backend environment/settings, not client requests or published logs.

## Shared response cache and persistent data

The `api_cache` PostgreSQL table stores JSONB response bodies keyed by a SHA-256 digest of HTTP method, URL, and serialized payload. `cache_get` enforces the caller-provided maximum age; `cache_put` upserts the body and refreshes `fetched_at`. The table is shared across application processes using the database. `cached_get` supports JSON and text, adds OpenAlex credentials only to the outgoing request and excludes those secret parameters from cache-key construction; HTTP and decoding failures become `ExternalAPIError`. Portal uses its POST path and arXiv calls repository cache primitives directly, each with its own parameters and freshness policy. A cache hit prevents an upstream request but does not itself create domain records or guarantee RAG indexing.

Persistence roles are separate: Portal `Call` records live in the calls table; HTTP response bodies live in `api_cache`; RAG documents/chunks and their vectors live in `documents`; call rules and call embeddings have separate storage. Do not infer that every cached response is indexed or that all RAG documents are workspace-private.

## RAG indexing, visibility, and retrieval

`rag.py` accepts labelled `DocIn` records for calls, papers, arXiv texts, CORDIS, funded projects, publications, and project-list items. Text is split into chunks of at most 3,200 characters with 400-character overlap. New rows use a content hash over source, reference, and chunk, and uniqueness is scoped by workspace ID; repeating the same scoped content does not create duplicate chunks. New chunks are embedded in batches only when OpenRouter is available. Embedding errors are logged and skipped, leaving the inserted documents searchable by PostgreSQL full-text search.

`search_knowledge` retrieves up to 20 English PostgreSQL full-text matches and, when OpenRouter is available, up to 20 pgvector matches. It merges ranks by reciprocal rank fusion and returns the top `k`. Vector-search errors are logged and do not discard the keyword results. Visibility includes global documents (`workspace_id = ''`) and documents for the current workspace. The optional source filter narrows results; agent calls also pass the selected call ID so call-text matches are limited to the active call (an empty call ID excludes call documents). Shared call/paper/CORDIS documents can therefore be visible across workspaces, while workspace-scoped consortium projects and publications are not visible to another workspace.

The source callers—not the RAG store—choose what enters the knowledge base. Search indexes selected live call cards only when LLM-backed scoring is active. OpenAlex paper and CORDIS retrieval tools index their results; arXiv search indexes summaries and the separately consented full-text tool indexes successful full texts. Organisation suggestions are not indexed. The SEA and PM `search_knowledge` tool searches stored content and does not call an external source.

## Failure behavior and configuration

`ExternalAPIError` is an application error with HTTP status 502, a source, a user-safe message, and optional diagnostic detail. The FastAPI application handler serializes application errors as a code and safe message and logs diagnostic detail. Portal failures in workspace Search produce filtered example calls with `fallback: true`; in startup matching they produce example candidates while later graph steps may continue. OpenAlex and arXiv agent tools generally catch source errors and return the safe message as tool content. Startup matching catches award/institution failures into notices and can retain partial project evidence. A live source or model failure not caught by its caller follows that endpoint's application/SSE error boundary rather than falling back to Action preview. RAG embedding failures do not prevent full-text insertion or keyword search.

Settings load from `backend/.env` with environment overrides. `SEDIA_API_KEY` defaults to `SEDIA`; `PORTAL_SEARCH_URL` and `PORTAL_TOPIC_URL` have defaults, though topic details are not fetched in the current client. `OPENALEX_API_KEY` is optional and is sent only on outgoing OpenAlex requests. `OPENROUTER_API_KEY` enables model use, and `OPENROUTER_BASE_URL` selects its OpenAI-compatible endpoint. `/api/models` returns model metadata and LLM availability, not external-service credentials. The arXiv three-second delay coordinates a single process only; multiple workers may exceed a global service policy unless deployment adds shared coordination.

## Focused tests and safe changes

`backend/tests/test_portal.py` covers Portal metadata parsing, date-derived status, HTML and description helpers, cached pagination, and upstream errors. `backend/tests/test_search_and_rules.py` covers example-call fallback, keyword-only preview, live embedding ranking, and supporting call-rule behavior. `backend/tests/test_startup_matches.py` exercises the match API with recorded Portal/OpenAlex responses, startup-specific guard behavior, Portal fallback, ranking, query/tool budget limits, and partial model failures. `backend/tests/test_startup_knowledge.py` covers CORDIS participant parsing/import refresh and skip-if-loaded behavior, failed downloads, contribution statistics, and missing-data/no-SME notices. `backend/tests/test_preview.py` checks whole-Action template preview events and representative generated results. `backend/tests/test_v02_backend.py` covers arXiv gate rules and Atom parsing, OpenAlex helper/ranking behavior, RAG chunking/deduplication/workspace visibility, and agent-tool/graph behavior. `backend/tests/test_call_scope.py` checks active-call filtering in knowledge search. `backend/tests/test_agent_context.py` exercises an arXiv consent interrupt followed by a skipped resume, and checks that request context is isolated and removed across pauses; it does not exercise the approved full-text fetch path end-to-end. Selected tests support these cases, not a guarantee that all upstream error variants, cache concurrency, or consent decisions are covered.

When adding or modifying a source, keep transport and parsing in a client, make cache freshness and secret handling explicit, translate upstream errors consistently, and decide independently which domain records and RAG documents to persist. Wire a tool into the appropriate SEA/PM list and context gates deliberately; put user-consent requirements at the call site before a costly or expansive fetch. Test the actual caller/action path rather than inferring availability from a client class alone. See [Agent Runtime](../architecture/agent-runtime.md), [Workspace and Persistence](../concepts/workspace-and-persistence.md), [Configuration and Runtime](../operations/configuration-and-runtime.md), and [Agent Actions and Proposal Drafting](../workflows/agent-actions-and-proposal-drafting.md).
