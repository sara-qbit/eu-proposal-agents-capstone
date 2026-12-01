---
type: system architecture
title: System Boundaries and Request Architecture
description: Maps ownership and request flow across the browser, FastAPI, domain services, PostgreSQL, LangGraph runtime, and external providers. Explains JSON and SSE paths, persistence and error boundaries, and why the health endpoint is not a readiness check.
tags: [architecture, backend, api, frontend, workspace, persistence]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-965cc6f8f01a0788709d401a
    resource: repo://backend/src/app/agents/call_rules.py
  - id: openwiki-source-5ef4118e23e264a838849d5d
    resource: repo://backend/src/app/agents/eligibility.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-8188e61ce9e428cb78ccd979
    resource: repo://backend/src/app/clients/funding_tenders.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-1c52d61998c9b54a7735287a
    resource: repo://backend/src/app/domain/workspace.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-932b292ebb1a78b38a2e9f16
    resource: repo://frontend/e2e/v11.spec.ts
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-5174365eeb57ccabff28f37e
    resource: repo://frontend/src/app/four-page/page.tsx
  - id: openwiki-source-d4b92f1d765f5ddc2eac0b9a
    resource: repo://frontend/src/app/full-proposal/page.tsx
  - id: openwiki-source-29575dcd676d721266d3f3f1
    resource: repo://frontend/src/app/pager/page.tsx
  - id: openwiki-source-22cc25acc12440a3cdc3b4a6
    resource: repo://frontend/src/app/planning/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
  - id: openwiki-source-c79d84f879e559cd7b812ec5
    resource: repo://frontend/src/components/DraftPage.tsx
  - id: openwiki-source-ce9f97b07d28c86b985a71d2
    resource: repo://frontend/src/lib/actions.ts
  - id: openwiki-source-4735c40fd9ffe1e0754310f9
    resource: repo://frontend/src/lib/api.ts
  - id: openwiki-source-bf04404809e776f90d2d89b5
    resource: repo://frontend/src/lib/workspace.tsx
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# System Boundaries and Request Architecture

## Ownership at a glance

The Next.js browser renders the UI and keeps an optimistic local view of the active Workspace. The Python FastAPI service owns Workspace validation, domain operations, provider credentials and calls, and persistence. PostgreSQL stores shared Workspace and application data; a separately initialized LangGraph PostgreSQL runtime owns graph checkpoints and the long-term-memory Store. The backend exposes explicit HTTP routes and service calls: requests are not routed by an LLM supervisor graph.

Workspace IDs locate shared records; there is no user authentication or per-user authorization. Anyone who obtains a `?ws=` link can read and change that Workspace. The selected model is a browser preference, not Workspace data. The browser sends model choices, never provider keys.

Search and Eligibility are synchronous JSON operations. Agent Actions use a separate SSE path. Provider access is conditional on each operation: Funding & Tenders Portal calls support Search, OpenRouter supports model calls and embeddings, and Actions can use OpenAlex, arXiv, or other backend tools. Without an OpenRouter key, Actions use template previews; Search can still use keyword ranking and Portal example calls when the Portal fails.

```mermaid
sequenceDiagram
    participant Browser as Next.js browser
    participant Client as Workspace and request clients
    participant API as FastAPI routes
    participant Domain as Search, rules, and Planner
    participant Runner as Action runner
    participant DB as PostgreSQL
    participant Provider as Portal and model services
    Browser->>Client: Edit Workspace or request work
    Client->>API: JSON or Action POST
    API->>DB: Load Workspace
    alt JSON operation
        API->>Domain: Search, resolve rules, or plan
        Domain->>Provider: Optional external request
        Domain-->>API: Domain result
        API->>DB: Persist applicable state or usage
        API-->>Client: JSON response or AppError JSON
    else SSE Action
        API->>Runner: Run named stage pipeline
        Runner->>Provider: Model or optional data-source calls
        Runner->>DB: Save stage result and usage
        Runner-->>Client: Progress, content, interrupt, result, or error events
        Client-->>Browser: Apply events and render state
    end
```
*The diagram separates the JSON route boundary from streamed Actions; provider calls and writes vary by operation.*

## Browser and Workspace synchronization

The root layout uses `WorkspaceProvider`. On startup, the provider selects the `ws` query parameter before the browser's `eu-agents.workspace` local-storage entry. It loads that ID or creates a Workspace if none is present. If the backend reports an invalid/missing ID as a `UserInputError` with field `ws`, the provider creates a replacement. It stores the resolved ID locally and forms a share URL from it. This is a locator-only share mechanism, not access control.

The model preference is kept under a separate local-storage key, `eu-agents.model`, and is sent with model-backed requests. Ordinary edits update local React state immediately, accumulate a partial Workspace patch, and are sent after a 500 ms debounce. A change of target is flushed without the ordinary delay. Save errors are surfaced by the provider. For operations that must see pending edits, callers can use `saveNow`; it is a separate HTTP PATCH, not a transaction with the later request, so either request may fail independently. Switching targets also has backend behavior: the API shelves call-scoped agent results, key answers, and work packages under the old call and restores any saved state for the new call.

`frontend/src/lib/api.ts` wraps JSON `fetch` calls. `NEXT_PUBLIC_API_URL` overrides `http://127.0.0.1:8000`; a network failure becomes an `ApiError` with code `network`, while a non-2xx JSON response becomes an `ApiError` carrying backend `error`, `message`, and optional `field`. `frontend/src/lib/actions.ts` is a different adapter: it posts JSON, parses SSE `data:` frames, and passes parsed events to UI callbacks. A transport failure or non-OK response is surfaced as an `error` event before streaming. These adapters do not send provider secrets.

## Backend lifecycle, readiness, and failure boundaries

Run the API with `uv run python -m app` from `backend/`; Uvicorn binds to `127.0.0.1:8000`. The entrypoint selects a selector event loop on Windows for psycopg. During FastAPI lifespan startup, optional LangSmith tracing is configured, the application database schema and general connection pool are initialized, and then a separate LangGraph connection pool, checkpointer, and Store are initialized against the resolved database URL. Shutdown closes the graph runtime pool and then the general database pool. The general pool is capped at eight connections; the runtime pool at six. Runtime accessors raise if the checkpointer or Store has not been initialized.

Do not treat `/api/health` as a readiness probe. It returns `{"ok": true, "llm_available": ...}` and reports whether an OpenRouter key is configured; it does not query PostgreSQL or call `runtime.ready()`. The runtime readiness helper exists internally but is not part of that endpoint. Database and graph-runtime initialization happen as startup work before the app lifespan serves requests; their failure is not reported by a richer health payload. `/api/models` similarly exposes the configured model menu and the `llm_available` flag, not a provider connectivity test.

Route handlers own transport orchestration: they load Workspace records, invoke a domain operation or Action service, construct response data, and persist applicable state and usage. `AppError` subclasses are translated to JSON `{error, message, field?}` with their status code; input errors use 422, external-service and invalid model-output errors use 502, and an input `field` is included when supplied. The SSE wrapper has its own boundary: typed application errors become `error` events with safe user messages, while unexpected exceptions are logged and become a generic `app_error` event without a traceback. A JSON request's unexpected exception is not converted by this `AppError` handler and remains a server error. CORS origins are configured by `cors_origins`; CORS is a browser policy, not identity or authorization.

## JSON routes and domain ownership

The API currently includes:

- Workspace create, get, and patch routes. Workspaces are Pydantic objects serialized as JSONB. PATCH loads current state, ignores `id` and `agent_data`, rejects unknown top-level fields, merges the rest, validates the merged model, and persists it. When `target` changes, call-scoped state is switched before the rest of the patch is applied; `key_answers` in that patch is discarded so the old call's answers are not carried across. Changes to `projects`, `pubs`, or `target` also trigger project-list reindexing.
- `POST /api/workspaces/{id}/search` runs fixed `run_search`, stores compact recent result identifiers in Workspace `agent_data`, and logs usage when input-token usage is nonzero. The pipeline fetches Portal calls, filters by programme/action/cluster, scores, applies eligibility badges, sorts and caps results at 20, and optionally explains up to ten results. Portal failure returns example calls. Embedding/model failure falls back to keyword scoring; explanation failure does not discard results.
- `GET /api/workspaces/{id}/eligibility` resolves a general or call-specific target and evaluates the resolved rules against Workspace partners using deterministic code. Call-specific rule extraction may use a structured model call; when unavailable or unsuccessful, the response can use baseline rules marked as unchecked. Search badges use example, cached, or general rules rather than performing this extraction. Usage is logged when rule resolution incurred it.
- Target options, deterministic `/planner`, usage summary, call brief, and project-list routes. The call brief is extracted and cached; project-list changes are persisted/reindexed separately from Workspace JSON.
- `/chat/{agent}`, `/agent-data`, and `/memories` routes expose chat history, selected public state and allowed user edits, and long-term memories. These JSON routes do not make generation/resume a JSON operation: generation and resume use SSE.
- `/api/health` and `/api/models` expose the limited status and model-menu metadata described above.

The Search domain owns retrieval/scoring and fallback behavior; the Eligibility domain owns deterministic rule evaluation. The Planner computes rule-based planning output. The API composes those services but does not itself contain a universal domain router. External API caching, calls, call rules, usage, documents and vector data are repository-backed; operation-specific fallback behavior should not be mistaken for guaranteed external-service availability.

## SSE Actions and paused runs

`POST /api/workspaces/{id}/actions/{action}` and `POST /api/workspaces/{id}/runs/{thread_id}/resume` return EventSource responses. The action name selects an explicit pipeline in `agents/actions.py`—for example `best_partners` runs SEA then PM. Stage graphs are built lazily and cached, with graph checkpointing provided by the LangGraph runtime. There is no supervisor selecting an arbitrary graph from a prompt.

Model-backed stages build context from Workspace, the selected call, available memories, and relevant project/call information; tools may call backend data sources. The runner emits progress, chat token/message, interrupt, result, and error events. A completed stage applies only its owned result fields, logs stage usage, and saves the Workspace before a subsequent stage constructs fresh context. Chat message validation and guards run before model work, and `actions_per_hour` is enforced per Workspace.

If there is no OpenRouter key, the runner takes the preview path: it emits a preview notice, generates supported template responses from Workspace inputs, saves applicable results, reports zero usage, and does not run model-backed graphs. Draft preview state is explicitly not an Evaluator score. In model-backed runs, an interrupt saves pending action/stage/model/parameter metadata in Workspace `agent_data` and returns a `thread_id`; LangGraph checkpoint state is keyed by that thread ID. Resume requires both the pending Workspace metadata and the matching checkpoint, and a pending run cannot resume under a different target. A missing pending record is a user-input error. The API stream wrapper then converts errors into safe SSE events.

```mermaid
stateDiagram-v2
    [*] --> Running: Action POST with model configured
    [*] --> Preview: Action POST without model key
    Running --> Running: Stage result saved before next stage
    Running --> Paused: Graph emits interrupt
    Paused --> Running: Resume with thread id and pending metadata
    Running --> Completed: Result event
    Running --> Failed: Error event
    Paused --> Failed: Pending metadata missing or target changed
    Preview --> Completed: Template result saved
    Completed --> [*]
    Failed --> [*]
```
*Model-backed Actions may pause and resume through checkpoint state; no-key Actions complete through template preview behavior.*

## Persistence and external-service boundary

PostgreSQL with `pgvector` is the durable application store. The schema includes Workspace JSONB, keyed API cache, calls and embeddings, extracted call rules, document chunks for text/vector retrieval, and usage records. `DATABASE_URL` selects an external database; if empty, the database module starts an embedded `pgserver` under the configured data directory. Workspace repository methods serialize and reconstruct the Pydantic model. Application queries use the general pool; LangGraph checkpoint and memory operations use the separate runtime pool and objects.

Provider credentials and integration logic stay on the backend. The configured Funding & Tenders Portal client caches responses and converts service failures to an `ExternalAPIError`; Search uses example calls on Portal failure. OpenRouter supplies model calls and embeddings, while OpenAlex and arXiv tools are available to applicable Action stages. The OpenRouter key determines configured LLM availability, not live service health. Model identifiers are validated against the backend model menu. Settings also control database location, CORS origins, Portal/OpenAlex configuration, LangSmith tracing, and the per-Workspace Action rate limit. See [Configuration and Runtime](../operations/configuration-and-runtime.md).

## Feature status and validation limits

Search and Eligibility are connected to JSON routes; Planning uses the deterministic Planner plus SEA/PM Actions; Pager and Four Page use streamed drafting and human review, with template drafts in no-key mode. Full-Proposal remains a coming-soon placeholder. See [Agent Runtime](agent-runtime.md), [Workspace and Persistence](../concepts/workspace-and-persistence.md), [Agent Actions and Proposal Drafting](../workflows/agent-actions-and-proposal-drafting.md), and [Call Search and Eligibility](../workflows/call-search-and-eligibility.md) for deeper feature-specific behavior. Historic roadmap statements in the [agents specification](../../docs/SPEC-agents.md) should not override observed current routes; the [one-graph-per-Action ADR](../../docs/adr/0001-one-graph-per-action.md) records rationale rather than serving as runtime evidence.

`backend/tests/test_api.py` covers representative Workspace creation and patching, unknown-field errors, missing workspaces, model metadata, target options, and Eligibility behavior through an in-process ASGI client. `test_preview.py` checks template Action behavior without an LLM; focused Search, Eligibility, and graph tests cover their respective domain behavior. Shared test setup clears provider credentials and uses an isolated temporary embedded PostgreSQL database; this establishes offline behavior, not live provider availability. The Playwright `frontend/e2e/v11.spec.ts` checks selected share-link and Planning UI affordances, not every browser-to-provider workflow or access control.
