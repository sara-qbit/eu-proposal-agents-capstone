---
type: quickstart and navigation guide
title: Quickstart and Wiki Route Map
description: Set up and run the FastAPI backend and Next.js frontend locally or with Docker Compose, configure optional services, and select focused checks. Use the route map to find architecture, persistence, workflow, integration, operations, and testing guidance for a change.
tags: [quickstart, development, navigation, testing]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-070c6307b3860e1806baf566
    resource: repo://backend/pyproject.toml
  - id: openwiki-source-28f9d105f295c2f43b43e862
    resource: repo://backend/src/app/__main__.py
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-fd69a96645200aeecfab0422
    resource: repo://backend/src/app/tracing.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-5f1614d88a037d265a05cfa6
    resource: repo://frontend/e2e/v01.spec.ts
  - id: openwiki-source-648c319bee2c56d1430d0d5e
    resource: repo://frontend/e2e/v02.spec.ts
  - id: openwiki-source-0cb52415a2ce6cb972def45b
    resource: repo://frontend/e2e/v03.spec.ts
  - id: openwiki-source-932b292ebb1a78b38a2e9f16
    resource: repo://frontend/e2e/v11.spec.ts
  - id: openwiki-source-a67a61b15a799417aa411956
    resource: repo://frontend/next.config.ts
  - id: openwiki-source-1047363cf615000e4c9bb694
    resource: repo://frontend/package.json
  - id: openwiki-source-2090dca405aa9c3acd6c7ff8
    resource: repo://frontend/playwright.config.ts
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Quickstart and Wiki Route Map

The application is a Next.js frontend backed by a FastAPI service. Run them in separate terminals for local development, or use Compose to start the complete stack. Local development requires Python 3.12 or newer with `uv`, and Node.js 22.22+ or 24.15+ (Vitest and jsdom require these versions). Keep provider secrets in `backend/.env`, not frontend configuration.

## Run locally

### Backend

From `backend/`, create the ignored environment file and start the API:

```bash
cp .env.example .env
# Edit .env as needed
uv sync
uv run python -m app
```

The API listens on `http://127.0.0.1:8000`; interactive docs are at `/docs`. Startup initializes PostgreSQL and the graph runtime before serving; shutdown closes the runtime and database pool. An empty `DATABASE_URL` starts embedded PostgreSQL with data under `backend/.pgdata`; a supplied URL connects to that PostgreSQL server instead. Initialization creates PostgreSQL's `vector` extension, so the selected database must support it. Keep `.pgdata` between runs unless you intend to reset local data.

`backend/.env.example` documents the OpenRouter, optional LangSmith, database, Portal, OpenAlex, registration, cookie, and rate-limit settings. `OPENROUTER_API_KEY` enables model-backed features. Without it, Actions can return input/template-based preview results, while call search uses keyword ranking when Portal data is available; a Portal retrieval failure instead uses filtered example calls. LangSmith tracing requires server tracing configuration and a key, and a Workspace owner must opt that Workspace into sharing traces. `GET /api/health` reports database reachability, LLM configuration/reachability, and model-check status; it returns HTTP 503 only when the database ping fails. See [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md) for settings, startup lifecycle, and operational failure modes.

If you need the CORDIS participant data used by the startup matching SME figures, run the import from `backend/` once per database (it downloads the data):

```bash
uv run python -m app.import_cordis --if-empty
```

### Frontend

In another terminal, from `frontend/`:

```bash
npm install
npm run dev
```

Open `http://localhost:3000` and create an account. The browser sends requests to its own `/api/*` origin; Next.js rewrites those requests to the backend. Server-side `BACKEND_URL` selects the backend and defaults to `http://127.0.0.1:8000`. The backend address and API keys do not need to be exposed to browser code. Backend CORS origins are configurable and default to `http://localhost:3000`; the usual local browser path goes through the same-origin Next.js proxy.

The frontend owns presentation and sends API requests; backend routes own persistence and integration work. See [System Boundaries](architecture/system-boundaries.md) for request boundaries and [Workspace and Persistence](concepts/workspace-and-persistence.md) for data ownership and lifecycle.

## Run with Docker Compose

Compose starts PostgreSQL with pgvector, the backend, the frontend, and a one-off CORDIS participant import. From the repository root, prepare the two environment files before starting:

```bash
cp backend/.env.example backend/.env   # fill in OPENROUTER_API_KEY and, for shared use, INVITE_CODE
cp .env.example .env                   # set POSTGRES_PASSWORD to letters and digits
docker compose up --build
```

Open `http://localhost:3000`. Compose requires Docker with Compose v2.

`POSTGRES_PASSWORD` has no default: Compose stops until it is set in the root `.env`. The database service is not published to the host. Compose injects its own `DATABASE_URL` into the backend, overriding the setting in `backend/.env`; the frontend proxy is built to use `http://backend:8000`. The `db` health check gates backend startup, the backend health check uses `GET /api/health`, and the frontend waits for the backend to be healthy. The `cordis-import` job runs after backend health and uses `--if-empty`, so it imports only when the participant table is empty. `docker compose ps` shows service status. The database persists in the `pgdata` volume across restarts. Changing the password of an already initialized volume requires resetting it; **`docker compose down -v` deletes the database volume and its data**. Keep `COOKIE_SECURE=false` for local HTTP and enable it only when serving over HTTPS. See [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md) for operational settings and lifecycle details.

## Focused validation

From `backend/`, run tests and Ruff checks:

```bash
uv run pytest
uv run ruff check src tests
uv run ruff format --check
```

The default pytest command enforces a 90% coverage threshold. For a focused module, such as `tests/test_api.py`, `tests/test_portal.py`, `tests/test_search_and_rules.py`, or `tests/test_preview.py`, run `uv run pytest --no-cov tests/test_preview.py` (replace the path as appropriate); run the broader suite after changes crossing module boundaries. Test fixtures clear OpenRouter and LangSmith credentials, use an isolated temporary embedded PostgreSQL database, and provide `clean_db` to truncate relevant tables. Tests mock or control external-service and model behavior, so a passing offline test does not establish live-provider behavior.

From `frontend/`, run unit tests, lint, and (if needed) a standalone TypeScript check:

```bash
npm test
npm run lint
npx tsc --noEmit
```

For browser journeys, start both local services first, install browser binaries if needed with `npx playwright install`, then run from `frontend/`:

```bash
npx playwright test
```

Playwright uses `E2E_BASE_URL` or defaults to `http://localhost:3000`; its config does not launch either service. The journeys register accounts, so the backend's normal rate limit may need a local override such as `REQUESTS_PER_ADDRESS=1000`. Tests are split into a deterministic project and a serial live project; use `npx playwright test --project=deterministic` for deterministic journeys or `npx playwright test --project=live --no-deps` for live journeys. Live tests call models or outside services and can depend on provider behavior. Coverage includes overview/model selection, search and eligibility, planning, live idea/impact/work-plan generation, Pager drafting and review, security-guard chat behavior, and impact-chat availability. See [Validation Strategy](testing/validation-strategy.md) for suite boundaries and focused test choices.

## Route map

Choose the page closest to the ownership or behavior being changed. Cross-boundary work often needs both the relevant architecture/workflow page and targeted validation.

- **Frontend/API responsibilities, request paths, and service boundaries:** [System Boundaries](architecture/system-boundaries.md).
- **Graph execution, Action streaming, pauses, and agent safeguards:** [Agent Runtime](architecture/agent-runtime.md).
- **Workspace state, roles, persistence, and lifecycle:** [Workspace and Persistence](concepts/workspace-and-persistence.md).
- **External Portal, OpenAlex, arXiv, CORDIS, and model-provider data paths:** [External Data Sources](integrations/external-data-sources.md).
- **Agent Actions, proposal planning, drafting, and review:** [Agent Actions and Proposal Drafting](workflows/agent-actions-and-proposal-drafting.md).
- **Call retrieval, ranking, saved calls, and eligibility decisions:** [Call Search and Eligibility](workflows/call-search-and-eligibility.md).
- **Startup profiles, matching, outreach, and follow-up:** [Startup Matching and Follow-up](workflows/startup-matching-and-follow-up.md).
- **Environment, startup, database selection, health, and runtime operations:** [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md).
- **Backend tests, browser journeys, and validation selection:** [Validation Strategy](testing/validation-strategy.md).
