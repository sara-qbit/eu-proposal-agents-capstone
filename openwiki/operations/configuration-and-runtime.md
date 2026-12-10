---
type: operations guide
title: Configuration, Startup, and Runtime Behavior
description: Explains backend and frontend configuration, secret ownership, database selection and lifecycle, and optional services used at runtime. Covers startup dependencies, model checks and fallbacks, health reporting, degraded behavior, and operational observability.
tags: [configuration, startup, runtime, operations, postgres, llm, tracing]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-8999fd1e3c1a7be3f902f940
    resource: repo://backend/.env.example
  - id: openwiki-source-600e7dce49b27b22f5486b40
    resource: repo://backend/Dockerfile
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
  - id: openwiki-source-6187e224b3e09993b9803cf3
    resource: repo://backend/src/app/api/privacy.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-a6e664d0583164291f666bc0
    resource: repo://backend/src/app/db/cordis.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-794db0b6e734a88c2daf0260
    resource: repo://backend/src/app/import_cordis.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-320ce4c1a5c72181a4bd01ca
    resource: repo://backend/src/app/model_checks.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-fd69a96645200aeecfab0422
    resource: repo://backend/src/app/tracing.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-e201e686a785f09b6d899f0b
    resource: repo://compose.yaml
  - id: openwiki-source-cc3f1d0259a2efebbe62cecf
    resource: repo://frontend/Dockerfile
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
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Configuration, Startup, and Runtime Behavior

The application has a browser-facing Next.js frontend and a FastAPI backend. In the normal setup, the browser calls same-origin `/api/*` paths and Next.js rewrites them to the backend; provider credentials and database access remain server-side. Run and configure the processes independently, or use the Compose stack described below. For the broader ownership split, see [System Boundaries](../architecture/system-boundaries.md); workspace persistence is described in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Local setup and process startup

The backend requires Python 3.12 or newer. From the repository's `backend/` directory, install dependencies, copy the settings template, and start the API:

```bash
cd backend
uv sync
cp .env.example .env
uv run python -m app
```

The module entry point runs Uvicorn on `127.0.0.1:8000`. On Windows it selects a selector event loop for psycopg compatibility. FastAPI lifespan first disables implicit/global tracing, initializes the application database and schema, then initializes LangGraph's PostgreSQL persistence before yielding to serve requests. Failure in either required database initialization prevents normal request service. A model-catalogue check starts in the background and does not delay startup. On normal shutdown the check is cancelled and both the LangGraph and application pools are closed.

```mermaid
flowchart TD
    Start["Start API process"] --> Trace["Disable implicit tracing"]
    Trace --> AppDB["Initialize application database and schema"]
    AppDB --> GraphDB["Initialize LangGraph pool and persistence"]
    GraphDB --> Serve["Serve requests and check models in background"]
    Serve --> CloseGraph["Close LangGraph runtime"]
    CloseGraph --> CloseApp["Close application pool"]
    AppDB -. "failure prevents serving" .-> Fail["Startup fails"]
    GraphDB -. "failure prevents serving" .-> Fail
```

*This shows required lifespan initialization order, the non-blocking model check, and normal shutdown order.*

For local frontend development, install dependencies and run Next.js from `frontend/` in a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`. `npm run build`, `npm start`, and `npm run lint` are also provided. `next.config.ts` rewrites `/api/:path*` to `BACKEND_URL`, defaulting to `http://127.0.0.1:8000`. The proxy keeps the backend address out of browser configuration and makes the session cookie first-party. In local development, set `BACKEND_URL` in the frontend server environment if the backend is elsewhere; it is not a `NEXT_PUBLIC_*` setting. In the standalone frontend Docker image, rewrites are fixed at build time: `frontend/Dockerfile` supplies `BACKEND_URL` as a build argument, and Compose sets it to `http://backend:8000`. Rebuild that image to change the container destination. The backend CORS default, `http://localhost:3000`, is for direct cross-origin browser requests; the normal same-origin rewrite path does not require a direct browser call to the backend origin.

The workspace provider requests the signed-in user's workspaces and opens the most recently opened one; if there are none, it creates one. It stores selected model and unsaved edits in local storage. Workspace edits are debounced before PATCH requests, and failed unsaved edits remain in a browser backup for retry. See [Workspace and Persistence](../concepts/workspace-and-persistence.md).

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
    API->>Provider: Optional Portal or AI provider request
    API-->>Next: JSON result or structured error
    Next-->>Browser: Proxied response
```

*This shows the same-origin proxy and the backend's database and optional external-service boundary.*

## Environment configuration and secrets

Backend settings use Pydantic Settings, load `backend/.env`, allow environment-variable overrides, ignore unknown settings, and are cached by `get_settings()` for the process. Restart the backend after changing them. The template and defaults are in [`backend/.env.example`](../../backend/.env.example) and [`backend/src/app/config.py`](../../backend/src/app/config.py).

| Setting | Purpose and behavior |
| --- | --- |
| `OPENROUTER_API_KEY` | Enables OpenRouter chat and embedding calls when non-empty. Keep it in backend configuration; it is never sent to the browser. |
| `OPENROUTER_BASE_URL` | OpenAI-compatible API endpoint, default `https://openrouter.ai/api/v1`. |
| `FALLBACK_MODELS` | JSON list of model keys tried when the selected model is unavailable; defaults to `gemini-2.5-flash-lite` then `claude-haiku-5.5`. Set `[]` to disable configured fallbacks. |
| `DATABASE_URL` | Optional PostgreSQL connection URI. Empty selects local embedded PostgreSQL described below. |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Optional tracing. A run can be traced only when server tracing is enabled, the API key is present, and its workspace opts in. Project defaults to `eu-proposal-agents`. |
| `LANGSMITH_ENDPOINT`, `LANGSMITH_WORKSPACE_ID` | Optional tracing endpoint and workspace context. |
| `CORS_ORIGINS` | Allowed browser origins for direct cross-origin requests; defaults to `http://localhost:3000`. |
| `SEDIA_API_KEY` | EU Funding & Tenders Portal search API key; defaults to `SEDIA`. |
| `OPENALEX_API_KEY` | Optional OpenAlex key. Without one, requests use the public anonymous quota. |
| `PORTAL_SEARCH_URL`, `PORTAL_TOPIC_URL` | Configurable Portal API endpoints, with production service URLs as defaults. |
| `PGDATA_DIR` | Embedded PostgreSQL data directory; defaults to `backend/.pgdata`. |
| `INVITE_CODE`, `COOKIE_SECURE` | Account registration gate and HTTPS-only session-cookie option. Empty invite code permits open registration; use only for local development. |
| `REQUESTS_PER_ADDRESS`, `FAILED_SIGN_INS_PER_EMAIL`, `RATE_LIMIT_MINUTES` | Sign-in, registration and share/join rate limits; defaults are 10 requests per address, 5 failed sign-ins per email, and a 15-minute window. |
| `BACKEND_URL` | Frontend server-side Next.js rewrite destination; defaults to `http://127.0.0.1:8000`. For the standalone Docker image it is a build argument. |

Keep backend credentials in the ignored local `.env` or a deployment secret manager, never in public frontend variables. `backend/Dockerfile` builds the application without copying `.env`, local database data, or `backend/private` into the image. Compose supplies the backend env file at runtime and overrides its `DATABASE_URL` with the Compose database URI.

## PostgreSQL lifecycle and persistence

PostgreSQL with the `vector` extension is required. With `DATABASE_URL` empty, `resolve_database_url()` launches a local `pgserver` using `PGDATA_DIR` (default `backend/.pgdata`); its data persists across backend restarts. A managed or separately operated PostgreSQL service can be selected with `DATABASE_URL` and must support pgvector.

The FastAPI lifespan initializes persistence before serving. `init_db()` connects, creates the vector extension and application schema idempotently, then opens an async application pool (1–8 connections) whose connections register pgvector support. LangGraph initializes separately against the same resolved URL with a 1–6 connection pool, a PostgreSQL checkpointer for paused graph runs, and a PostgreSQL Store for long-term memory. Both pools close on normal shutdown. Accessing the application pool or graph facilities before initialization raises a runtime error rather than silently operating without persistence.

The schema stores workspaces as JSONB; users, sessions, memberships, and share tokens; API cache; calls and call embeddings; extracted call rules; documents and document embeddings/full-text vectors; token/cost usage; and CORDIS participant statistics. Workspace JSON is read and saved through repository operations. The embedded server's `cleanup_mode="stop"` preserves its configured data directory; it is distinct from the temporary database used by tests.

## Compose deployment and data import

The root `compose.yaml` provides a single-host deployment of PostgreSQL/pgvector, the backend, frontend, and a one-off CORDIS participant importer. To start it, create the two environment files and supply the required database password:

```bash
cp backend/.env.example backend/.env
cp .env.example .env
# Set POSTGRES_PASSWORD in .env, then configure backend/.env keys as needed.
docker compose up --build
```

Compose refuses to start until `POSTGRES_PASSWORD` is set in the root `.env`. The password is interpolated into the backend's `DATABASE_URL`, so use letters and digits as the template advises. The database port is not published to the host; its `pgdata` named volume persists across container recreation. The database health check gates backend startup, and the frontend waits for backend health. Backend health is defined in `backend/Dockerfile` as a request to `GET /api/health`; it is unhealthy when the database is down. The frontend container has its own root-page health check. Services use restart policies for ongoing services; the importer is a one-off job with restart disabled.

On its first stack startup, `cordis-import` waits for a healthy backend (and thus an initialized schema), then runs `python -m app.import_cordis --if-empty`. It skips the import if participant rows already exist. For a monthly refresh, run `docker compose run --rm cordis-import python -m app.import_cordis`; without `--if-empty`, the importer replaces the participant rows with the newly fetched data. The import is separate from API startup. To discard the Compose database and its imported data, `docker compose down -v` removes the persistent volume; changing `POSTGRES_PASSWORD` alone does not change credentials in an existing database volume.

```mermaid
flowchart TD
    Password["Set root POSTGRES_PASSWORD"] --> DB["PostgreSQL pgvector service"]
    DB --> DBHealthy["Database health check passes"]
    DBHealthy --> Backend["Backend initializes schema and graph persistence"]
    Backend --> APIHealthy["GET /api/health returns 200"]
    APIHealthy --> Frontend["Frontend starts"]
    APIHealthy --> Import["CORDIS importer runs once with --if-empty"]
    Backend --> Import
```

*This shows Compose's dependency and first-import ordering; CORDIS data import is a one-off job, not part of API lifespan.*

`render.yaml` describes the public-demo backend deployment: Render builds `backend/Dockerfile` from `main`, requests secrets such as `DATABASE_URL`, `OPENROUTER_API_KEY`, and `INVITE_CODE` through its dashboard, and probes `/api/health`. A failed health check prevents the new version from replacing the previous one. It sets `COOKIE_SECURE=true` for HTTPS and configures port 8000. The deployment requires an externally managed PostgreSQL URI that supports pgvector.

## Tracing, privacy, and health

LangSmith tracing is disabled globally at backend startup. It is not enabled merely by setting `LANGSMITH_TRACING` or by providing a key: the server must have both enabled tracing and a non-empty API key, and the individual workspace must opt in. An owner controls that workspace-level choice through its privacy settings; it defaults to false in the database. When not both configured and opted in, runs explicitly execute with tracing disabled.

Traced inputs, outputs, errors, and run metadata pass through an allowlist-based anonymizer before transmission. It retains run mechanics such as model, token usage, tool/run IDs, and selected message metadata; other values are replaced by `[redacted]`. Newly added fields are hidden by default until explicitly allowlisted. Tracing can therefore show how an agent ran without sending proposal text, partner data, or budget values as ordinary content.

`GET /api/health` pings PostgreSQL and returns HTTP 503 only when that database check fails. It separately reports whether the OpenRouter key is configured and the latest model-check reachability, status, and problems. A model-list failure or model mismatch is visible but does not make the API unhealthy; the endpoint is not an end-to-end probe of every provider. The container and Render health checks therefore verify database-backed API readiness, not that all optional integrations work.

## Optional AI, model selection, and failure behavior

OpenRouter is the shared chat and embedding boundary. A missing `OPENROUTER_API_KEY` makes `llm_available` false; health and model metadata remain available, but operations requiring chat or embeddings cannot complete as normal AI work. Embeddings use `openai/text-embedding-3-small` with 1536 dimensions. `GET /api/models` returns the default key, selectable model keys and labels, and whether the OpenRouter key is configured. The selectable catalogue currently exposes `gpt-6-luna` as default and Gemini; other configured models are fallback-only. The frontend stores the chosen key locally and sends it on model-aware requests. The backend rejects unknown keys as user-input errors.

Chat calls use structured JSON-schema output and a 90-second timeout. Transient connection and selected HTTP failures are retried against the same model first; unavailable-model/provider failures can proceed through the fallback chain. When another model was selected, the default is tried first, followed by configured fallbacks, excluding models reported missing by the latest model check. Fallback notices are returned by supported flows. An unusable answer from a fallback model can advance to the next candidate; an unusable answer from the originally selected model is an error. The model check compares configured chat and embedding model IDs and prices against OpenRouter catalogues. It starts in the background, logs and exposes problems through health, repeats daily after a completed check, and retries every five minutes if it cannot read a catalogue. A chat model reported missing is excluded from runtime fallback choices.

- **No OpenRouter key:** Search skips embedding ranking and AI-generated explanations. With live Portal results it ranks by keyword overlap and returns a preview notice. If Portal retrieval fails, it filters bundled example calls by query keywords and marks the response as fallback. Agent Actions use preview behavior rather than normal model execution. Document text can be inserted without embeddings, and RAG retains full-text matches; vector ranking is unavailable.
- **OpenRouter failure after configuration:** Required structured chat or embedding operations raise an external API error rather than presenting an AI answer as successful. Search, RAG, call-rule extraction, and other optional enrichment paths can retain keyword or other fallback behavior where implemented. Provider failures are reported as safe HTTP 502 errors unless the calling flow handles them as a fallback.
- **Funding Portal failure:** Search substitutes bundled example calls and marks its response as fallback. Do not assume unrelated external data clients share this fallback. See [External Data Sources](../integrations/external-data-sources.md).
- **Backend unreachable:** The frontend API client shows a message instructing the operator to start `uv run python -m app` in `backend/`. A non-JSON proxy failure is mapped to this message.
- **Database unavailable:** Required schema setup or pool opening fails startup; a database failure after startup makes the health route return 503. PostgreSQL is not optional.

Application errors are returned as `{ "error": ..., "message": ... }`, adding `field` for user-input errors when supplied. User-input errors use HTTP 422; external API and invalid structured-output errors use HTTP 502. The handler logs diagnostic detail server-side while returning the safe user message. Authentication and authorization errors use 401 and 403.

## Usage and server-side observability

The backend records per-workspace usage including input tokens, output tokens, estimated cost, action/model, and timestamps. `GET /api/workspaces/{workspace_id}/usage` aggregates token totals, cost, and record count. The shared-header `UsageBadge` polls every ten seconds and displays cumulative tokens, cost, and recorded agent-call count when usage exists; search can also report per-request usage. Backend logs include application error details, provider/model-check issues, and fallback transitions. Health exposes database and model-check status without exposing provider credentials.

## Validation and operational checks

Run backend tests from `backend/` with `uv run pytest`. Session-scoped test settings clear OpenRouter and LangSmith keys and force `DATABASE_URL` empty. The database fixture starts a temporary embedded PostgreSQL server in a temporary directory, then closes pools and removes that directory at teardown. Tests mock provider and HTTP integrations rather than calling real services. The `clean_db` fixture truncates application tables between tests, while `llm_on` enables a test key only for tests of configured-AI paths. Windows tests select a selector event loop for psycopg.

`test_api.py` verifies model metadata, workspace and eligibility behavior, missing workspaces, and structured validation-error responses. `test_model_checks.py` exercises health reporting, missing and price-mismatched models, unreadable model lists, rechecking, and model fallback behavior with mocked OpenRouter catalogues. Focused search, rule, Portal, eligibility, preview, and versioned backend tests cover their respective behavior. Frontend package scripts provide `npm run lint` and `npm run build`.

For a concise architectural overview follow [System Boundaries](../architecture/system-boundaries.md); for test strategy see [Validation Strategy](../testing/validation-strategy.md).
