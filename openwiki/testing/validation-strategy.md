---
type: testing strategy
title: Validation and Test Strategy
description: Explains how isolated backend tests, static checks, browser journeys, and live model evaluation protect different contracts. Shows where fixtures and mocks isolate external services, which end-to-end checks require running services or credentials, and how to select focused validation for changes across agent, workspace, API, and integration boundaries.
tags: [testing, validation, pytest, playwright, fixtures, evaluation]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-04T06:22:34.463Z
sources:
  - id: openwiki-source-281a2547aa68fe98931a19e6
    resource: repo://backend/eval/run.py
  - id: openwiki-source-070c6307b3860e1806baf566
    resource: repo://backend/pyproject.toml
  - id: openwiki-source-28f9d105f295c2f43b43e862
    resource: repo://backend/src/app/__main__.py
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-a96eacb10e847678cddd25c2
    resource: repo://backend/tests/fixtures/portal_search.json
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-a94c890f49af6c006888b518
    resource: repo://backend/tests/test_call_scope.py
  - id: openwiki-source-41c1864f1038e52b1bd9163c
    resource: repo://backend/tests/test_eligibility.py
  - id: openwiki-source-6ded07fc21ef1795168a844f
    resource: repo://backend/tests/test_portal.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-4dc09bbaca244759f710e7bc
    resource: repo://backend/tests/test_search_and_rules.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-908bad806ebc8e72d29e6149
    resource: repo://backend/tests/test_v03_backend.py
  - id: openwiki-source-a56838ed35ce9e89d7d0d492
    resource: repo://backend/tests/test_v10_backend.py
  - id: openwiki-source-3ac17dafb75eec50d34cea93
    resource: repo://backend/tests/test_v15_backend.py
  - id: openwiki-source-5f1614d88a037d265a05cfa6
    resource: repo://frontend/e2e/v01.spec.ts
  - id: openwiki-source-648c319bee2c56d1430d0d5e
    resource: repo://frontend/e2e/v02.spec.ts
  - id: openwiki-source-0cb52415a2ce6cb972def45b
    resource: repo://frontend/e2e/v03.spec.ts
  - id: openwiki-source-932b292ebb1a78b38a2e9f16
    resource: repo://frontend/e2e/v11.spec.ts
  - id: openwiki-source-7683c20625973326af9f58b6
    resource: repo://frontend/e2e/v15.spec.ts
  - id: openwiki-source-1047363cf615000e4c9bb694
    resource: repo://frontend/package.json
  - id: openwiki-source-2090dca405aa9c3acd6c7ff8
    resource: repo://frontend/playwright.config.ts
generated: { by: "openwiki/0.9.0", at: "2026-12-04T06:22:34.463Z" }
---

# Validation and Test Strategy

## Validation layers and boundaries

Choose a check that protects the changed contract. Backend pytest covers isolated rules, persistence, API behavior, and agent control flow; Ruff and frontend static checks cover source quality and compilation; Playwright checks rendered journeys against running services; and the optional evaluation task samples model quality. These checks answer different questions. Passing an offline test does not prove that OpenRouter or the EU Funding & Tenders Portal is available, and a mocked model response does not measure a live model's quality.

```mermaid
flowchart TD
    Change["Code change"] --> Pytest["Backend pytest"]
    Pytest --> Rules["Rules and agent control flow"]
    Pytest --> API["API and database contracts"]
    Pytest --> Doubles["Fixtures and external-service doubles"]
    Change --> Static["Ruff and frontend checks"]
    Static --> FrontStatic["Lint, typecheck, and production build"]
    Change --> Browser["Playwright journeys"]
    Browser --> UI["Next.js UI"]
    UI --> APIService["Running FastAPI service"]
    APIService --> External["Portal and configured model services"]
    Change --> Eval["Optional AI evaluation"]
    Eval --> Model["OpenRouter models and embeddings"]
    Eval --> Measures["RAG, tool use, and evaluator rounds"]
```
*The layers distinguish isolated checks from browser journeys and evaluation that depend on live services, credentials, or model behavior.*

## Backend pytest: fixtures, seams, and contracts

The pytest configuration in [`backend/pyproject.toml`](../../backend/pyproject.toml) discovers tests under `tests`, uses automatic async mode, and sets session-scoped fixture and test event loops. The autouse session fixture in [`backend/tests/conftest.py`](../../backend/tests/conftest.py) clears OpenRouter and LangSmith keys and the configured database URL so tests do not use real services. The `db` fixture starts temporary embedded PostgreSQL/pgvector and closes the graph runtime and database before removing it. Tests requesting `clean_db` truncate workspace, API cache, call, call-rule, usage, document, user, session, membership, and share-token tables. `llm_on` provides a dummy key only; tests still stub or intercept model/network work. Windows uses a selector event-loop policy for psycopg. `signed_in_client` exercises auth registration and uses HTTPX `ASGITransport`, rather than opening a TCP connection.

The suite is organized around behavior, with controlled dependencies at the boundary:

- [`test_eligibility.py`](../../backend/tests/test_eligibility.py) tests the deterministic evaluator directly: consortium composition, country and partner-type limits, Gender Equality Plan checks, closed calls, missing data, and warning conditions. Keep these rule assertions distinct from probabilistic extraction of call-specific conditions.
- [`test_search_and_rules.py`](../../backend/tests/test_search_and_rules.py) checks query tokenization, keyword and embedding ranking, filters, keyword-only preview ranking, Portal-down fallback, and merging confident versus uncertain extracted conditions. `respx` intercepts Portal HTTP; embeddings, similarity results, and structured LLM output are replaced with controlled responses. It also checks condition extraction caching and wrapping call text as untrusted data. These tests verify behavior for supplied inputs, not model quality.
- [`test_portal.py`](../../backend/tests/test_portal.py) parses the checked-in `fixtures/portal_search.json`, including status/deadline and section parsing, current-call filtering, and pagination. `respx` supplies pages and a 503 failure; a PostgreSQL cache prevents repeat requests in the test. This validates parsing/cache/error handling without requiring Portal uptime.
- [`test_api.py`](../../backend/tests/test_api.py) uses `httpx.AsyncClient` with `ASGITransport` to exercise FastAPI in-process, without a TCP server. It covers model metadata, workspace creation and patching, eligibility after a change, target options, and shaped errors for an unknown field or absent workspace.
- [`test_call_scope.py`](../../backend/tests/test_call_scope.py) protects call isolation: switching calls shelves and restores call-bound agent results, answers, and work packages; chat thread ids and memories are call-scoped; and knowledge search excludes a different call's documents while retaining non-call sources. It includes API target-switch behavior as well as domain/helper checks.
- [`test_preview.py`](../../backend/tests/test_preview.py) runs actions without an LLM key and verifies the preview event and deterministic templates for ideas and chat, an eight-part Pager, and key-question answers. This is an offline fallback contract, not generated-model quality.
- [`test_safeguards.py`](../../backend/tests/test_safeguards.py) tests safety-guard failure-closed behavior through the API, rejects tools outside an agent's allowlist, enforces a shared per-run budget across sequential and parallel calls, and checks input length caps. The doubles make guard and agent behavior controllable.
- [`test_model_checks.py`](../../backend/tests/test_model_checks.py) tests the health endpoint and model-check lifecycle using an `httpx.MockTransport` model catalogue and keyed fake models. It covers unavailable/mismatched model and price reporting, retrying a catalogue check after service recovery, fallback selection and notices, malformed output, and the safety check's no-fallback behavior; it does not require a live OpenRouter request.
- [`test_v02_backend.py`](../../backend/tests/test_v02_backend.py) covers planner deadlines and budget rules, OpenAlex/arXiv parsing and organization filtering, RAG chunking/deduplication/workspace visibility, tool invocation, and a scripted agent graph that handles a tool result. External responses and model behavior are supplied or faked.
- [`test_v03_backend.py`](../../backend/tests/test_v03_backend.py) protects Pager structure and writing order, scoring and recommendations, accepted Pager reuse, injection guarding, and action-rate limiting; model-dependent guard output is stubbed.
- [`test_v10_backend.py`](../../backend/tests/test_v10_backend.py) checks generated work-plan application, partner mapping and duration bounds, and detail/impact checks for missing deliverables, effort, result links, or KPI targets.
- [`test_v15_backend.py`](../../backend/tests/test_v15_backend.py) checks call-brief parsing and caching, preservation of named regulations, the `read_call_section` and project-list tools, per-call project-list visibility/reindexing, one bounded self-check retry, idea-assessment behavior, and preview-mode API behavior. Fake structured outputs and model objects isolate graph behavior.
- [`test_v16_backend.py`](../../backend/tests/test_v16_backend.py) checks extraction and precedence of call-stated TRL over user targets/defaults, that agent context does not invent an unstated TRL, call text parsing including the Portal's labeled TRL section, removal of general programme rules from call regulations, and tolerance of partially empty planning rows.

A test using HTTP doubles or monkeypatches only establishes behavior for the supplied response/data. It does not establish third-party uptime, uncaptured network behavior, or real-model quality.

## Frontend checks and browser journeys

[`frontend/package.json`](../../frontend/package.json) defines `npm run lint` (ESLint) and `npm run build` (`next build`). Playwright and TypeScript are development dependencies, but there is no package script for either: invoke the browser runner as `npx playwright test` and type-check separately with `npx tsc --noEmit` (also documented in the root README). Lint, typecheck, and build do not test UI-to-API behavior.

[`frontend/e2e/fixtures.ts`](../../frontend/e2e/fixtures.ts) registers a fresh user automatically for each browser test through the Next `/api` proxy, allowing the session cookie to be used by both the page and request fixture. Specs therefore exercise authenticated journeys, unless they explicitly use the signed-out fixture.

The Playwright suite combines interactions whose data is app-backed with agent journeys that make live calls:

- [`v01.spec.ts`](../../frontend/e2e/v01.spec.ts) checks the overview model selector, the search-to-eligibility journey, and eligibility changing after partner removal. Search can depend on Portal and model services; the API's preview behavior applies if no LLM key is configured.
- [`v02.spec.ts`](../../frontend/e2e/v02.spec.ts) checks planner, preparation, and funding-rule UI without AI, as well as live idea, impact-plan, and work-plan generation.
- [`v03.spec.ts`](../../frontend/e2e/v03.spec.ts) checks live Pager drafting, evaluator scoring and acceptance, and an off-topic refusal through the configured guard-model path.
- [`v11.spec.ts`](../../frontend/e2e/v11.spec.ts) checks that the impact-chat UI is available; it does not submit a message or validate a generated reply.
- [`v14.spec.ts`](../../frontend/e2e/v14.spec.ts) checks that planning results disappear when switching calls and return on switching back; it seeds the workspace through the API.
- [`v15.spec.ts`](../../frontend/e2e/v15.spec.ts) checks adding/removing a project-list entry for the selected call and a live idea-assessment journey. The list interaction still needs app services but not a model call; idea assessment requires the configured agent/model path.
- [`v16.spec.ts`](../../frontend/e2e/v16.spec.ts) checks that planning displays whether the TRL is absent from the call or sourced from it.
- [`v23.spec.ts`](../../frontend/e2e/v23.spec.ts) injects failed and successful API responses with `page.route` to check visible typed errors, retained edits, retry behavior for autosave and agent calls, and refusal of invalid edits. This focuses on frontend error/recovery behavior rather than real backend failures.

[`frontend/playwright.config.ts`](../../frontend/playwright.config.ts) uses `E2E_BASE_URL` or `http://localhost:3000`, sets a 120-second default timeout, captures screenshots and traces on failure, and writes list and HTML reports to `e2e-report`. It does not start the frontend or backend or mock their APIs globally. Start services yourself. The backend module entrypoint binds the API to `127.0.0.1:8000`; the frontend and API URL setup are documented in the [README](../../README.md). Browser failures can reflect unavailable services, credentials, live integrations, latency, or changed model output as well as a UI regression; use the trace and isolate the dependency before interpreting the result.

## Optional model evaluation

[`backend/eval/run.py`](../../backend/eval/run.py) is an optional live-dependent evaluation task, not part of pytest. Run it with the `eval` dependency group and a valid `OPENROUTER_API_KEY`. A full run expects two named calls already present in the database cache (search them in the app first), indexes them for RAG, and evaluates ten reference-answer questions using Ragas faithfulness, answer relevancy, context precision, and context recall. It also tests tool selection and key argument extraction in eleven scenarios, and collects first/final evaluator scores from recorded workspace drafting rounds. The `--tools-only` option reuses prior RAG results from `docs/eval-results.json` and reruns tool scenarios.

The runner writes `docs/evaluation-report.md` and `docs/eval-results.json`. It calls configured OpenRouter chat and embedding models; results depend on model behavior, service availability, cached calls, reference answers, and existing workspace history. Use the report to compare quality on these examples and investigate regressions, not as a deterministic offline gate or guarantee of all agent answers.

## Focused validation workflow

Run backend commands from `backend/` and frontend commands from `frontend/`. Start with the narrowest check that covers the changed boundary and widen when a change crosses layers. Pytest and Ruff are backend development dependencies; `uv sync` installs them unless development dependencies are excluded. Frontend lint and build are npm scripts; TypeScript and Playwright are invoked with `npx`.

| Change area | Narrow check | Broader check when warranted |
|---|---|---|
| Eligibility rules or call-condition handling | `uv run pytest tests/test_eligibility.py` and/or `uv run pytest tests/test_search_and_rules.py` | `uv run pytest` if routes or other agents also depend on the change |
| Portal parsing, cache, fallback, or search ranking | `uv run pytest tests/test_portal.py tests/test_search_and_rules.py` | Browser search journey to validate the configured live path |
| Call switching, scoped memories, or call-filtered search | `uv run pytest tests/test_call_scope.py` | Full suite and `v14.spec.ts` if visible workspace behavior changed |
| Preview behavior | `uv run pytest tests/test_preview.py` | Browser flow with the API deliberately running without an LLM key if validating UI fallback |
| API routes or persistence | `uv run pytest tests/test_api.py` | Full backend suite; browser test for changed UI/API interactions |
| Authenticated endpoints or permission behavior | Relevant auth, roles, sharing, or API test module | Browser journey using a fresh signed-in fixture when the UI contract changed |
| Guard, tool allowlist, rate limit, or model fallback | `uv run pytest tests/test_safeguards.py tests/test_model_checks.py` | Add affected action/API tests; use a live check only when validating provider configuration |
| Call brief, project list, idea assessment, or self-check | `uv run pytest tests/test_v15_backend.py` | `npx playwright test e2e/v15.spec.ts` for the rendered flow |
| TRL parsing, precedence, or planning context | `uv run pytest tests/test_v16_backend.py` | `npx playwright test e2e/v16.spec.ts` for the rendered note |
| Planner, RAG, tools, drafting, or impact/work-plan checks | Relevant `test_v02_backend.py`, `test_v03_backend.py`, or `test_v10_backend.py` | `uv run pytest` plus an appropriate live browser journey for cross-boundary changes |
| Frontend error, retry, or unsaved-edit behavior | `npx playwright test e2e/v23.spec.ts` | `npm run lint`, `npx tsc --noEmit`, and `npm run build` |
| Python style | `uv run ruff check` and `uv run ruff format --check` | — |
| Frontend types, lint, or production compilation | `npx tsc --noEmit`, `npm run lint`, or `npm run build` | `npx playwright test` for rendered behavior |
| Model quality or tool choice | `uv run --group eval python -m eval.run` | Inspect report and raw results; ensure cached calls, database, and credentials are ready |

For browser tests, start the API with `uv run python -m app` in `backend/`, then the frontend with `npm run dev` in `frontend/`; run `npx playwright test` from `frontend/`. Set `E2E_BASE_URL` for a frontend hosted elsewhere. Prefer a focused pytest file plus the relevant static check for fast feedback; reserve the full suite and live browser/evaluation runs for changes that touch those contracts.

For runtime ownership and integration boundaries, see [System Boundaries and Request Architecture](../architecture/system-boundaries.md), [Agent Runtime](../architecture/agent-runtime.md), [external data sources](../integrations/external-data-sources.md), and the [quickstart](../quickstart.md).
