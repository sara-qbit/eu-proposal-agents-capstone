---
type: operations guide
title: Configuration, Startup, and Runtime Behavior
description: Explains backend and frontend configuration, secret ownership, database selection and lifecycle, and optional services used at runtime. Covers startup dependencies, model checks and fallbacks, health reporting, degraded behavior, and operational observability.
tags: [configuration, startup, runtime, operations, postgres, llm, tracing]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-04T06:22:34.463Z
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
  - id: openwiki-source-320ce4c1a5c72181a4bd01ca
    resource: repo://backend/src/app/model_checks.py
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
generated: { by: "openwiki/0.9.0", at: "2026-12-04T06:22:34.463Z" }
---

# Configuration, Startup, and Runtime Behavior

The application has a browser-facing Next.js frontend and a FastAPI backend. In the normal setup, the browser calls same-origin `/api/*` paths and Next.js rewrites them to the backend; the provider credentials and database access remain server-side. Run and configure the two processes independently. For the broader ownership split, see [System Boundaries](../architecture/system-boundaries.md); workspace persistence is described in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Local setup and process startup

The backend requires Python 3.12 or newer. Its runtime dependencies include FastAPI/Uvicorn, Pydantic Settings, psycopg, pgserver, pgvector, and LangChain integrations. From the repository's `backend/` directory, install the project with `uv sync`, copy `.env.example` to `.env`, then start the API:

```bash
cd backend
uv sync
cp .env.example .env
uv run python -m app
```

The module entry point starts Uvicorn on `127.0.0.1:8000`. On Windows, it selects a selector event loop for psycopg compatibility. FastAPI lifespan configures optional tracing, initializes the application database, then initializes LangGraph's PostgreSQL runtime before yielding to serve requests. A required database, schema, or graph-persistence initialization failure prevents normal request service. During startup, a separate model-check task is launched but does not delay or block service. Normal shutdown cancels that task and closes the graph runtime and application pool.

```mermaid
flowchart TD
    Start["Start API process"] --> Trace["Configure optional tracing"]
    Trace --> AppDB["Initialize app database and schema"]
    AppDB --> GraphDB["Initialize LangGraph pool and persistence"]
    GraphDB --> Serve["Serve requests and check models in background"]
    Serve --> CloseGraph["Close LangGraph runtime"]
    CloseGraph --> CloseApp["Close application pool"]
    AppDB -. "failure prevents serving" .-> Fail["Startup fails"]
    GraphDB -. "failure prevents serving" .-> Fail
```

*This shows the lifespan's required initialization order, non-blocking model check, and normal shutdown order.*

In a second terminal, install frontend dependencies and start Next.js from `frontend/`:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. `npm run build`, `npm start`, and `npm run lint` are also provided for production build/start and linting. `next.config.ts` rewrites `/api/:path*` to `BACKEND_URL`, which is read by the Next.js server and defaults to `http://127.0.0.1:8000`. This proxy keeps the backend address out of browser configuration and makes the session cookie first-party. Set `BACKEND_URL` in the frontend server environment when the backend is elsewhere; it is not a `NEXT_PUBLIC_*` setting. The backend CORS default, `http://localhost:3000`, applies to direct cross-origin browser requests; the standard same-origin rewrite path does not require the browser to call the backend origin directly.

The workspace provider requests the signed-in user's workspaces and opens the most recently opened one; if there are none, it creates the first workspace. It stores the selected model and any unsaved edits in local storage. Workspace edits are debounced before PATCH requests, and failed unsaved edits remain in a browser backup for retry. The workspace model and lifecycle are covered in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

```mermaid
sequenceDiagram
    participant Browser
    participant Next as Next.js frontend and proxy
    participant API as FastAPI backend
    participant DB as PostgreSQL
    participant Provider as Optional providers
    Browser->>Next: Request same-origin /api path
    Next->>API: Rewrite request to BACKEND_URL
    API->>DB: Read or write workspace and application data
    Next->>API: Forward search or eligibility request
    API->>DB: Read cache, rules, vectors, and usage
    opt AI configured and needed
        API->>Provider: OpenRouter chat or embeddings
    end
    opt Portal or research data requested
        API->>Provider: External data API request
    end
    API-->>Next: JSON result or structured error
    Next-->>Browser: Proxied response
```

*This shows the same-origin Next.js proxy and the backend's database and optional provider boundaries for user requests.*

## Environment configuration and secrets

Backend settings use Pydantic Settings, load `backend/.env`, allow environment-variable overrides, ignore unknown settings, and are cached by `get_settings()` for the process. Restart the backend after changing them. The template and defaults are in [`backend/.env.example`](../../backend/.env.example) and [`backend/src/app/config.py`](../../backend/src/app/config.py).

| Setting | Purpose and behavior |
| --- | --- |
| `OPENROUTER_API_KEY` | Enables OpenRouter chat and embedding calls when non-empty. Keep it in backend configuration; it is never sent to the browser. |
| `OPENROUTER_BASE_URL` | OpenAI-compatible API endpoint, default `https://openrouter.ai/api/v1`. |
| `FALLBACK_MODELS` | JSON list of model keys attempted when the selected model is unavailable; the default is `gemini-2.5-flash-lite` followed by `claude-haiku-5.5`. Set `[]` to disable configured fallbacks. |
| `DATABASE_URL` | Optional PostgreSQL connection URI. Empty selects the local embedded server described below. |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Optional tracing. Setup occurs only when tracing is true and the key is non-empty; the project defaults to `eu-proposal-agents`. |
| `LANGSMITH_ENDPOINT`, `LANGSMITH_WORKSPACE_ID` | Optional tracing endpoint and workspace context; unset values are not copied into the process environment. |
| `CORS_ORIGINS` | Allowed browser origins for direct cross-origin requests; defaults to `http://localhost:3000`. |
| `SEDIA_API_KEY` | EU Funding & Tenders Portal search API key; defaults to `SEDIA`. |
| `OPENALEX_API_KEY` | Optional OpenAlex key. Without one, requests use the public anonymous quota. |
| `PORTAL_SEARCH_URL`, `PORTAL_TOPIC_URL` | Configurable Portal API endpoints, with production service URLs as defaults. |
| `PGDATA_DIR` | Embedded PostgreSQL data directory, default `backend/.pgdata`. |
| `INVITE_CODE`, `COOKIE_SECURE` | Account registration gate and HTTPS-only session-cookie option; see `.env.example` for local versus public-demo guidance. |
| `BACKEND_URL` | Frontend server-only Next.js rewrite destination; defaults to `http://127.0.0.1:8000`. |

The example sets `LANGSMITH_TRACING=true`, but tracing is configured only when `LANGSMITH_API_KEY` is also present. At startup, tracing variables are copied into the process environment with `setdefault`, preserving values already present there. Store backend credentials in the ignored local `.env` or a deployment secret manager, never in public frontend variables.

## PostgreSQL lifecycle and persistence

PostgreSQL with the `vector` extension is required. With `DATABASE_URL` empty, `resolve_database_url()` launches a local `pgserver` using `PGDATA_DIR` (default `backend/.pgdata`); its data persists across backend restarts. A managed or separately operated PostgreSQL service can be selected with `DATABASE_URL` and must support pgvector.

The FastAPI lifespan initializes persistence before serving. `init_db()` connects, creates the vector extension and application schema idempotently, then opens an async application pool (1–8 connections) whose connections register pgvector support. LangGraph initializes separately against the same resolved URL with a 1–6 connection pool, a PostgreSQL checkpointer for paused graph runs, and a PostgreSQL Store for long-term memory. Both pools close on normal shutdown. Accessing the application pool or graph facilities before initialization raises a runtime error rather than silently operating without persistence.

The application schema stores workspaces as JSONB; users, sessions, memberships, and share tokens; API cache; calls and call embeddings; extracted call rules; documents and document embeddings/full-text vectors; and token/cost usage. Workspace JSON is read and saved through repository operations. The embedded server's `cleanup_mode="stop"` preserves its configured data directory; it is distinct from the temporary database used by tests.

## Optional AI, model selection, and health

OpenRouter is the shared chat and embedding boundary. A missing `OPENROUTER_API_KEY` makes `llm_available` false; health and model metadata remain available, but operations requiring chat or embeddings cannot complete as normal AI work. Embeddings use `openai/text-embedding-3-small` with 1536 dimensions. The current selectable chat catalogue exposes `gpt-6-luna` as default and Gemini. Additional configured model keys are fallback-only and are not listed as user-selectable models. Model prices estimate chat cost from token usage when OpenRouter does not report cost; embedding cost is estimated from text length.

`GET /api/models` returns the default key, selectable model keys and labels, and whether the OpenRouter key is configured. The frontend persists the chosen key locally and sends it with model-aware search, eligibility, and agent requests. The backend resolves keys against its configured catalogue and rejects unknown keys as user-input errors.

The `model_checks` background task reads OpenRouter's chat and embedding model lists and compares configured IDs and prices with the advertised catalogue. It logs problems and reports them through health; a missing chat model is excluded from runtime fallback choices. A successful check repeats after 24 hours; an unreadable list is retried after five minutes. The check never blocks startup. `GET /api/health` pings the database and returns HTTP 503 only when that database check fails. It separately reports whether the LLM key is configured, the last model-check reachability/status, configured fallback models, and model-check problems. Thus a model-list check failure or model mismatch is visible but does not make the API unhealthy; health is not an end-to-end probe of every provider.

Chat calls use structured JSON-schema output, a 90-second timeout, and configured retry/fallback behavior. Transient connection and selected HTTP failures are retried against the same model first; unavailable-model/provider failures can pass to the fallback chain. When another model was selected, the default model is tried first, followed by configured fallback keys, excluding models reported missing by the latest model check. Fallback notices are returned to users for supported flows. A malformed answer from the selected model raises a structured-output error; an unusable fallback can pass on to the next candidate.

### Degraded behavior and operational failures

- **No OpenRouter key:** Search skips embedding ranking and AI-generated explanations. With live Portal results it ranks by keyword overlap and returns a preview notice. If Portal retrieval fails, search filters bundled example calls by query keywords and marks the response as fallback. Agent Actions use templates and emit preview results rather than running model-backed graphs. Document text can be inserted without embeddings, and RAG retains full-text matches; vector ranking is unavailable.
- **OpenRouter failure after configuration:** Required structured chat or embedding operations raise an external API error rather than presenting an AI answer as successful. Search, RAG, call-rule extraction, and other optional enrichment paths can retain keyword or other fallback behavior where implemented. Provider failures are reported as safe HTTP 502 errors unless the calling flow handles them as a fallback.
- **Funding Portal failure:** Search substitutes bundled example calls and marks its response as fallback. Do not assume unrelated external data clients share this fallback. See [External Data Sources](../integrations/external-data-sources.md).
- **Backend unreachable:** The frontend API client shows a message instructing the operator to start `uv run python -m app` in `backend/`. The Next.js rewrite returns a non-JSON server error when its backend is down, which the client also maps to this message.
- **Database unavailable:** Required schema setup or pool opening fails startup; a database failure after startup makes the health route return 503. PostgreSQL is not optional.

The API exception handler returns application errors as `{ "error": ..., "message": ... }`, adding `field` for user-input errors when supplied. User-input errors use HTTP 422; external API and invalid structured-output errors use HTTP 502. The handler logs diagnostic detail server-side while returning the safe user message. Other typed errors include authentication and authorization failures (401 and 403).

## Usage and server-side observability

The backend records per-workspace usage including input tokens, output tokens, estimated cost, action/model, and timestamps. `GET /api/workspaces/{workspace_id}/usage` aggregates token totals, cost, and record count. The shared-header `UsageBadge` polls every ten seconds and displays cumulative tokens, cost, and recorded agent-call count when usage exists; search can also report per-request usage. Backend logs include application error details, provider/model-check issues, and fallback transitions; health exposes current database and model-check status without exposing provider credentials.

## Validation and operational checks

Run backend tests from `backend/` with `uv run pytest`. Session-scoped test settings clear OpenRouter and LangSmith keys and force `DATABASE_URL` empty. The database fixture starts a temporary embedded PostgreSQL server in a temporary directory, then closes pools and removes that directory at teardown. Tests mock provider and HTTP integrations rather than calling real services. The `clean_db` fixture truncates application tables between tests, while `llm_on` enables a test key only for tests of configured-AI paths. Windows tests select a selector event loop for psycopg.

`test_api.py` verifies model metadata, workspace and eligibility behavior, missing workspaces, and structured validation-error responses. `test_model_checks.py` exercises health reporting, missing and price-mismatched models, unreadable model lists, rechecking, and model fallback behavior with mocked OpenRouter catalogues. Focused search, rule, Portal, eligibility, preview, and versioned backend tests cover their respective behavior. Frontend package scripts provide `npm run lint` and `npm run build`.

For a concise architectural overview follow [System Boundaries](../architecture/system-boundaries.md); for test strategy see [Validation Strategy](../testing/validation-strategy.md).
