---
type: operations guide
title: Configuration, Startup, and Runtime Behavior
description: Explains backend and frontend configuration, secret ownership, database selection and lifecycle, and the optional services used at runtime. Covers startup dependencies, preview and fallback behavior, health reporting, and operational checks.
tags: [configuration, startup, runtime, operations, postgres, llm, tracing]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
sources:
  - id: openwiki-source-8999fd1e3c1a7be3f902f940
    resource: repo://backend/.env.example
  - id: openwiki-source-070c6307b3860e1806baf566
    resource: repo://backend/pyproject.toml
  - id: openwiki-source-28f9d105f295c2f43b43e862
    resource: repo://backend/src/app/__main__.py
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-a67a61b15a799417aa411956
    resource: repo://frontend/next.config.ts
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
  - id: openwiki-source-532515554fa2762fbdb14472
    resource: repo://frontend/src/components/Header.tsx
  - id: openwiki-source-bf55199e972bbd0114014fbd
    resource: repo://frontend/src/components/ModelSelector.tsx
  - id: openwiki-source-951a1b261d1c20bc09555676
    resource: repo://frontend/src/components/UsageBadge.tsx
  - id: openwiki-source-4735c40fd9ffe1e0754310f9
    resource: repo://frontend/src/lib/api.ts
  - id: openwiki-source-bf04404809e776f90d2d89b5
    resource: repo://frontend/src/lib/workspace.tsx
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# Configuration, Startup, and Runtime Behavior

The application runs as a browser-facing Next.js frontend and a separate FastAPI backend. The frontend calls the backend over JSON HTTP; provider keys and database access remain backend-side. Start and configure both processes independently. For the broader ownership split, see [System Boundaries](../architecture/system-boundaries.md); workspace persistence is described in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Local setup and process startup

The backend requires Python 3.12 or newer. Its declared runtime dependencies include FastAPI/Uvicorn, Pydantic Settings, psycopg, pgserver, pgvector, and the LangChain/OpenAI integrations. From the repository's `backend/` directory, install the project with `uv sync`, copy `.env.example` to `.env`, then start the API:

```bash
cd backend
uv sync
cp .env.example .env
uv run python -m app
```

The module entry point starts Uvicorn on `127.0.0.1:8000`. On Windows, it selects a selector event loop for psycopg compatibility. FastAPI's lifespan configures optional tracing, initializes the application database, then initializes LangGraph's persistence runtime before yielding to serve requests. A required database, schema, or graph persistence initialization failure prevents the app from reaching normal request service. On normal shutdown, the graph runtime and application pool are closed.

```mermaid
flowchart TD
    Start["Start API process"] --> Trace["Configure optional tracing"]
    Trace --> AppDB["Initialize app database and schema"]
    AppDB --> GraphDB["Initialize LangGraph pool and persistence"]
    GraphDB --> Serve["Serve requests"]
    Serve --> CloseGraph["Close LangGraph runtime"]
    CloseGraph --> CloseApp["Close application pool"]
    AppDB -. "failure prevents serving" .-> Fail["Startup fails"]
    GraphDB -. "failure prevents serving" .-> Fail
```

*This shows the lifespan's required initialization order and the normal shutdown order; startup failures occur before request service begins.*

In a second terminal, install frontend dependencies and start Next.js from `frontend/`:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. `npm run build`, `npm start`, and `npm run lint` are also provided for production build/start and linting. `next.config.ts` currently adds no proxy or rewrite. The frontend API adapter uses `NEXT_PUBLIC_API_URL` when provided, otherwise it calls `http://127.0.0.1:8000`. This is public frontend configuration, not a secret. Backend credentials and server-only settings must never be placed in `NEXT_PUBLIC_*` variables.

On initial load, the shared workspace provider reads the `ws` query parameter or the stored workspace id, asks the API to load it, and creates a new workspace if none exists or the id is invalid. It stores the active workspace id and model selection in local storage; edits are applied locally and sent as debounced backend patches. The share URL includes the workspace id as `?ws=...`. Backend CORS allows `http://localhost:3000` by default; configure `CORS_ORIGINS` if the browser is served from another origin. The middleware allows all methods and headers. See [Workspace and Persistence](../concepts/workspace-and-persistence.md) for the persistence model.

```mermaid
sequenceDiagram
    participant Browser
    participant Frontend as Next.js frontend
    participant API as FastAPI backend
    participant DB as PostgreSQL
    participant Provider as Optional providers
    Frontend->>API: Load or create workspace
    API->>DB: Read or write workspace
    Frontend->>API: Search or eligibility request
    API->>DB: Cache, rules, vectors, usage
    opt AI configured and needed
        API->>Provider: OpenRouter chat or embeddings
    end
    opt Portal or research data requested
        API->>Provider: External data API request
    end
    API-->>Frontend: JSON result or structured error
    Frontend-->>Browser: Render result and notices
```

*This shows the startup-dependent storage boundary and optional remote work triggered by later user requests; an individual action need not call every provider.*

## Environment configuration and secrets

Settings are loaded by Pydantic Settings from `backend/.env`, with environment variables available to override them. `get_settings()` caches one settings object in-process, so restart the backend after changing settings. Unknown settings are ignored. The template and defaults are in [`backend/.env.example`](../../backend/.env.example) and [`backend/src/app/config.py`](../../backend/src/app/config.py).

| Setting | Purpose and behavior |
| --- | --- |
| `OPENROUTER_API_KEY` | Enables OpenRouter chat and embedding calls when non-empty. Keep it in backend configuration; the frontend never receives it. |
| `OPENROUTER_BASE_URL` | OpenAI-compatible API endpoint, default `https://openrouter.ai/api/v1`. |
| `DATABASE_URL` | Optional PostgreSQL connection URI. Empty selects the local embedded server described below. |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Optional tracing. Tracing setup occurs only when the boolean setting is true and the key is non-empty; the project defaults to `eu-proposal-agents`. |
| `LANGSMITH_ENDPOINT`, `LANGSMITH_WORKSPACE_ID` | Optional tracing endpoint and workspace context; unset values are not copied into the process environment. |
| `CORS_ORIGINS` | Allowed browser origins; defaults to `http://localhost:3000`. |
| `SEDIA_API_KEY` | EU Funding & Tenders Portal search API key; defaults to `SEDIA`. |
| `OPENALEX_API_KEY` | Optional OpenAlex key. Without one, requests use the public anonymous quota. |
| `PORTAL_SEARCH_URL`, `PORTAL_TOPIC_URL` | Configurable Portal API endpoints, with production service URLs as defaults. |
| `PGDATA_DIR` | Embedded PostgreSQL data directory, default `backend/.pgdata`. |

The example file sets `LANGSMITH_TRACING=true`, but tracing is configured only when `LANGSMITH_API_KEY` is also present. At startup, the app writes tracing variables into the process environment only if both conditions hold, using `setdefault` so pre-existing environment values are preserved. Keep backend credentials in the ignored local `.env` or a deployment secret manager, separate from public frontend settings.

## PostgreSQL lifecycle and persistence

PostgreSQL with the `vector` extension is required. With `DATABASE_URL` empty, `resolve_database_url()` launches a local `pgserver` using `PGDATA_DIR` (default `backend/.pgdata`); its data persists across restarts. This local mode is not the test database. A managed or separately operated PostgreSQL service can be selected with `DATABASE_URL` and must support pgvector.

The FastAPI lifespan initializes persistence before serving. `init_db()` connects, creates the vector extension and application schema idempotently, then opens an async pool (1–8 connections) whose connections register pgvector support. LangGraph then initializes against the same resolved URL using a separate pool (1–6 connections), with a PostgreSQL checkpointer for paused graph runs and a PostgreSQL Store for long-term memory. Both pools close on normal shutdown; the embedded server is configured with `cleanup_mode="stop"`. The application schema holds workspace JSON, API response cache, calls and embeddings, extracted call rules, documents and embeddings, and usage records. Accessing the app pool or graph facilities before initialization raises an explicit runtime error rather than silently operating without persistence.

## Optional AI and model selection

OpenRouter is the shared boundary for chat completions and embeddings. A missing `OPENROUTER_API_KEY` makes `llm_available` false; the app still exposes health and model metadata and can serve rule-based or preview behavior, but operations requiring chat or embeddings cannot complete normally. The fixed catalogue in `config.py` provides `gpt-6-luna` as default, plus Opus 5.5, Gemini, and Llama, mapped to OpenRouter model ids. Embeddings use `openai/text-embedding-3-small` with 1536 dimensions. Model prices estimate chat cost from reported token usage; embedding cost is estimated from text length.

`GET /api/models` returns the default, selectable model keys/labels, and `llm_available`; `/api/health` reports `ok` and whether the LLM key is configured, not readiness of every provider. It does not probe remote services; because database initialization is required before serving, a successful health response does imply the API completed startup, but it is not an end-to-end dependency check. The Overview model selector retrieves model metadata, displays a warning in preview mode, and persists the selected key in local storage. Search and eligibility requests pass the selected model; agent actions use it too. Unknown model keys are rejected as user-input errors. Chat uses structured JSON-schema output, a 90-second timeout, and up to two provider retries; malformed output is retried once by default before becoming an `LLMOutputError`. See [External Data Sources](../integrations/external-data-sources.md) for the other remote integrations.

### Degraded behavior when dependencies fail

- **No OpenRouter key:** Search skips embedding ranking and AI-generated explanations. With live Portal results, it ranks by keyword overlap and returns a preview notice. If the Portal is unavailable, search filters bundled example calls by query keywords and marks the response as fallback. Agent actions use templates built from workspace inputs and emit a preview event rather than running normal model-backed graphs. Document insertion can retain text without embeddings, and hybrid retrieval still returns full-text matches; vector-based ranking is unavailable.
- **OpenRouter failure after configuration:** Provider API errors become HTTP 502 `external_api_error` responses with user-safe messages; invalid structured output becomes HTTP 502 `llm_output_error`. Some flows explicitly skip or fall back on optional enrichment (for example, rule extraction can leave call-specific rules unchecked, and RAG can continue with keyword search if vector work fails). Required AI operations return an error rather than silently claiming an AI answer.
- **Funding Portal failure:** Search substitutes example data and marks its response as fallback; the frontend identifies example calls. Other external data clients have their own boundaries and should not be assumed to share this search fallback. See [External Data Sources](../integrations/external-data-sources.md).
- **Backend unreachable:** The frontend API adapter translates fetch/network failures into a visible message instructing the operator to start `uv run python -m app` in `backend/`.
- **Database unavailable:** Schema setup or pool opening fails, so the API cannot provide its normal workspace-backed service. PostgreSQL is not optional.

Backend application errors use `{ "error": ..., "message": ... }`, with `field` added for user-input errors. User-input errors use HTTP 422; external API and invalid model-output errors use HTTP 502. The handler logs diagnostic detail server-side while returning the safe user message to the client.

## Usage and status presentation

The backend records usage against a workspace and summarizes input tokens, output tokens, estimated cost, and record count at `GET /api/workspaces/{workspace_id}/usage`. Search and eligibility log usage when they report input tokens; agent action stages and chat guards write usage records as well. The frontend `UsageBadge` in the shared header polls this endpoint every ten seconds and, once there are records, displays cumulative tokens, cost, and the number of recorded calls for that workspace. Search can also display per-request usage. The shared status bar renders workspace/API errors as an alert; it does not claim that the health endpoint verifies every dependency.

## Validation and operational checks

Run backend tests from `backend/` with `uv run pytest`. Session-scoped test settings clear the OpenRouter and LangSmith keys and force `DATABASE_URL` empty; the database fixture starts a temporary embedded PostgreSQL server in a temporary data directory, then closes the pools and removes the directory. Tests mock LLM/HTTP integrations rather than calling real services. The `clean_db` fixture truncates workspace and related tables between tests, and `llm_on` enables a test key only for tests that need to exercise configured-AI paths. On Windows, the test event-loop policy also selects a selector loop for psycopg.

`test_api.py` verifies model metadata, workspace create/patch and eligibility behavior, missing workspaces, and the structured validation-error response. `test_preview.py` verifies template action results and preview events; `test_search_and_rules.py` checks keyword search in preview mode and example-call fallback. Search/rule, Portal, eligibility, preview, and versioned backend tests cover their focused behavior. Frontend package scripts provide `npm run lint` and `npm run build`.

For a concise architectural overview follow [System Boundaries](../architecture/system-boundaries.md); for test strategy see [Validation Strategy](../testing/validation-strategy.md).
