---
type: quickstart and navigation guide
title: Quickstart and Wiki Route Map
description: Start the FastAPI backend and Next.js frontend locally, configure the database and optional service credentials, and run focused checks. Use the route map to find architecture, persistence, workflow, integration, operations, and testing guidance for a change.
tags: [quickstart, development, navigation, testing]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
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
  - id: openwiki-source-1047363cf615000e4c9bb694
    resource: repo://frontend/package.json
  - id: openwiki-source-2090dca405aa9c3acd6c7ff8
    resource: repo://frontend/playwright.config.ts
  - id: openwiki-source-4735c40fd9ffe1e0754310f9
    resource: repo://frontend/src/lib/api.ts
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# Quickstart and Wiki Route Map

The application has a Next.js browser frontend and a separate FastAPI backend. Run them in separate terminals. The backend requires Python 3.12 or newer; the README specifies Node.js 20 or newer for the frontend. Backend integrations and credentials are configured server-side.

## Run locally

### Backend

From `backend/`, create the ignored local environment file and start the API:

```bash
cp .env.example .env
# Edit .env as needed
uv sync
uv run python -m app
```

The server listens at `http://127.0.0.1:8000` (interactive API docs at `/docs`). Startup initializes PostgreSQL and the graph runtime; shutdown closes them. With an empty `DATABASE_URL`, the backend starts embedded PostgreSQL and stores data under `backend/.pgdata`; otherwise it connects to the configured PostgreSQL server. The database needs the `vector` extension. Keep `.pgdata` across restarts and remove it only when intentionally resetting local data. `/api/health` reports `ok` and whether an OpenRouter key is configured; it does not check database readiness.

`OPENROUTER_API_KEY` enables model-backed features. Without it, Action workflows return template/input-based preview results and call search uses keyword ranking when Portal data is available. If Portal retrieval itself fails, search instead returns filtered example calls. LangSmith tracing requires both `LANGSMITH_TRACING=true` and `LANGSMITH_API_KEY`. Portal and OpenAlex settings are documented in `backend/.env.example`. Keep real credentials in the backend environment and never commit `.env`. See [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md) for settings, startup lifecycle, and dependency-failure behavior.

### Frontend

In a second terminal, from `frontend/`:

```bash
npm install
npm run dev
```

Open `http://localhost:3000`. The browser client defaults to `http://127.0.0.1:8000`; set `NEXT_PUBLIC_API_URL` in the frontend environment (for example, `frontend/.env.local`) and restart Next.js to use another backend. If the frontend origin changes, allow it in backend `cors_origins` (default `http://localhost:3000`). Keep external-service secrets in the backend environment, not frontend variables.

The browser calls the API, while persistence and external-service access are owned by backend workflows. See [System Boundaries and Request Architecture](architecture/system-boundaries.md) for request ownership and the JSON versus streamed Action paths.

## Focused validation

From `backend/`, run tests and lint checks:

```bash
uv run pytest
uv run ruff check src tests
uv run ruff format --check
```

Start narrow with the relevant module—for example, `uv run pytest tests/test_api.py`, `uv run pytest tests/test_portal.py`, `uv run pytest tests/test_search_and_rules.py`, or `uv run pytest tests/test_preview.py`—then broaden to the full suite for cross-cutting changes. Test fixtures clear the configured OpenRouter and LangSmith keys, use a temporary embedded PostgreSQL instance, and provide a `clean_db` fixture that truncates relevant tables. External-service and model behavior is controlled or mocked in individual tests; do not infer live-service behavior from these tests.

From `frontend/`, run ESLint and, if the change warrants it, a standalone TypeScript check:

```bash
npm run lint
npx tsc --noEmit
```

For browser journeys, start both services first, install Playwright browsers if needed with `npx playwright install`, then run from `frontend/`:

```bash
npx playwright test
```

Playwright accepts an alternate frontend URL through `E2E_BASE_URL`; its configuration does not start the services for you. The specs exercise overview/model selection, search and eligibility, planning, agent drafting, and sharing/impact-chat affordances. Some journeys touch Portal or model-backed workflows, so interpret failures against their external-service requirements; see [Testing and Validation Strategy](testing/validation-strategy.md) for test boundaries, focused suites, and failure interpretation.

## Route map

Choose the page that matches the change; cross-boundary features often need both an architecture or workflow explanation and focused validation.

- **Browser/API ownership, endpoints, startup boundaries:** [System Boundaries and Request Architecture](architecture/system-boundaries.md).
- **Graph stages, streamed Actions, pauses, and agent contracts:** [LangGraph Agent Runtime and Action Contracts](architecture/agent-runtime.md).
- **Planning, agent actions, and proposal drafting:** [Planning, Agent Actions, and Proposal Drafting](workflows/agent-actions-and-proposal-drafting.md).
- **Workspace state, persistence, and shared knowledge:** [Workspace, Persistence, and Shared Knowledge](concepts/workspace-and-persistence.md).
- **Portal, model, OpenAlex/CORDIS, arXiv, and retrieval integrations:** [External Data Sources, Models, and Retrieval](integrations/external-data-sources.md).
- **Call search, ranking, and eligibility behavior:** [Call Search and Eligibility Workflow](workflows/call-search-and-eligibility.md).
- **Environment, startup, secrets, and runtime operations:** [Configuration, Startup, and Runtime Behavior](operations/configuration-and-runtime.md).
- **Focused tests, browser journeys, and validation choices:** [Testing and Validation Strategy](testing/validation-strategy.md).
