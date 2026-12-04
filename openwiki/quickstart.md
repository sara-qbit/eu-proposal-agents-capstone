---
type: quickstart and navigation guide
title: Quickstart and Wiki Route Map
description: Set up and run the FastAPI backend and Next.js frontend locally, configure optional services, and choose focused checks. Use the route map to find architecture, persistence, workflow, integration, operations, and testing guidance for a change.
tags: [quickstart, development, navigation, testing]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-04T06:22:34.463Z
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
generated: { by: "openwiki/0.9.0", at: "2026-12-04T06:22:34.463Z" }
---

# Quickstart and Wiki Route Map

The application is a Next.js frontend backed by a FastAPI service. Run both locally in separate terminals. The backend requires Python 3.12 or newer and `uv`; the README specifies Node.js 20 or newer for the frontend. Secrets and external-service access belong on the backend.

## Run locally

### Backend

From `backend/`, create the ignored environment file and start the API:

```bash
cp .env.example .env
# Edit .env as needed
uv sync
uv run python -m app
```

The API listens on `http://127.0.0.1:8000`; interactive docs are at `/docs`. Startup initializes PostgreSQL and the graph runtime before serving requests, and shutdown closes them. An empty `DATABASE_URL` starts embedded PostgreSQL with data under `backend/.pgdata`; a configured URL connects to that PostgreSQL server instead. Initialization creates the PostgreSQL `vector` extension, so the selected database must support it. Keep `.pgdata` between runs unless you intend to reset local data.

`backend/.env.example` lists the OpenRouter, optional LangSmith, database, Portal, OpenAlex, registration invite-code, and cookie settings. `OPENROUTER_API_KEY` enables model-backed features; without it, Actions can return input/template-based preview results and call search uses keyword ranking when Portal data is available. If Portal retrieval fails, search uses filtered example calls. LangSmith tracing is applied only when tracing is enabled and a key is configured. `GET /api/health` reports database reachability, LLM configuration/reachability, and model-check status; it returns 503 when the database is down. See [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md) for settings, startup lifecycle, and operational failure modes.

### Frontend

In another terminal, from `frontend/`:

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. The browser sends requests to its own `/api/*` origin; Next.js rewrites those requests to the backend. The server-side `BACKEND_URL` setting can select another backend and defaults to `http://127.0.0.1:8000`. The browser does not need the backend address, and API keys must not be placed in frontend variables. Backend CORS origins are configurable (`http://localhost:3000` by default), though the normal local browser path is through the same-origin Next.js proxy.

The frontend owns presentation and sends API requests; backend routes own persistence and integration work. See [System Boundaries and Request Ownership](architecture/system-boundaries.md) for the request boundaries and [Workspace State and Persistence](concepts/workspace-and-persistence.md) for data ownership and lifecycle.

## Focused validation

From `backend/`, run the test suite and Ruff checks:

```bash
uv run pytest
uv run ruff check src tests
uv run ruff format --check
```

For a focused change, start with the corresponding test module—for example, `uv run pytest tests/test_api.py`, `uv run pytest tests/test_portal.py`, `uv run pytest tests/test_search_and_rules.py`, or `uv run pytest tests/test_preview.py`—then run broader checks when behavior crosses module boundaries. Test fixtures clear OpenRouter and LangSmith credentials, use a temporary embedded PostgreSQL instance, and expose `clean_db` to truncate relevant tables. Tests mock or otherwise control external-service and model behavior; a passing offline test does not establish live-provider behavior.

From `frontend/`, run linting and, when useful, the standalone TypeScript check:

```bash
npm run lint
npx tsc --noEmit
```

For browser journeys, start both services first, install browser binaries if necessary with `npx playwright install`, then run from `frontend/`:

```bash
npx playwright test
```

Playwright uses `E2E_BASE_URL` or defaults to `http://localhost:3000`; its configuration does not launch either service. The E2E suite covers overview/model selection, search and eligibility, planning, live agent drafting, evaluation/review, and impact chat. Some journeys depend on model behavior or live integrations, so interpret failures in light of those dependencies. See [Validation and Test Strategy](testing/validation-strategy.md) for suite boundaries and focused test choices.

## Route map

Choose the page closest to the ownership or behavior being changed. Cross-boundary work often needs both the relevant architecture/workflow page and targeted validation.

- **Frontend/API responsibilities, request paths, and service boundaries:** [System Boundaries and Request Ownership](architecture/system-boundaries.md).
- **Graph execution, Action streaming, pauses, and agent safeguards:** [Agent Runtime and Graph Execution](architecture/agent-runtime.md).
- **Workspace state, roles, persistence, and browser save behavior:** [Workspace State and Persistence](concepts/workspace-and-persistence.md).
- **Proposal planning, agent Actions, and drafting/review workflows:** [Agent Actions and Proposal Drafting](workflows/agent-actions-and-proposal-drafting.md).
- **Call retrieval, ranking, saved calls, and eligibility decisions:** [Call Search and Eligibility](workflows/call-search-and-eligibility.md).
- **Portal, OpenAlex/CORDIS, arXiv, OpenRouter, and embeddings:** [External Data and Model Integrations](integrations/external-data-sources.md).
- **Environment, startup, database selection, health, and runtime operations:** [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md).
- **Backend tests, browser journeys, and validation selection:** [Validation and Test Strategy](testing/validation-strategy.md).
