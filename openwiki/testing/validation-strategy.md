---
type: testing strategy
title: Testing and Validation Strategy
description: Maps isolated backend tests, preview-mode coverage, frontend static checks, browser journeys, and AI evaluation to the contracts they protect. Distinguishes deterministic or mocked checks from tests that require a running application, credentials, or live external services.
tags: [testing, validation, pytest, playwright, fixtures, evaluation]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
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
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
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
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# Testing and Validation Strategy

## Validation layers and boundaries

Choose the check that protects the changed contract. Backend pytest covers isolated rules, persistence, API behavior, and agent control flow; Ruff and frontend static checks cover source quality and compilation; Playwright covers rendered journeys against running services; and the optional evaluation task samples model quality. These checks answer different questions. Passing an offline test does not prove that OpenRouter or the EU Funding & Tenders Portal is available, and a mocked model response does not measure a live model's quality.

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
*The diagram separates isolated tests and static checks from browser journeys and model evaluation, which have running-service or external-dependency requirements.*

## Backend pytest: fixtures, seams, and contracts

The pytest configuration in [`backend/pyproject.toml`](../../backend/pyproject.toml) discovers tests under `tests`, uses automatic async mode, and sets session-scoped fixture and test event loops. [`backend/tests/conftest.py`](../../backend/tests/conftest.py) clears OpenRouter and LangSmith credentials and the configured database URL in its autouse session fixture. Its `db` fixture starts temporary embedded PostgreSQL/pgvector and closes the graph runtime and database before removing it; `clean_db` truncates workspace, cache, call, rules, usage, and document tables between tests that request it. The `llm_on` fixture supplies only a dummy key: tests still stub or intercept model/network work rather than contacting real services. Windows uses a selector event-loop policy for psycopg.

The suite is organized around contracts, with controlled dependencies at the boundary:

- [`test_eligibility.py`](../../backend/tests/test_eligibility.py) tests the deterministic evaluator directly: consortium composition, country and partner-type limits, Gender Equality Plan checks, closed calls, missing data, and warning conditions. Keep these rule assertions distinct from probabilistic extraction of call-specific conditions.
- [`test_search_and_rules.py`](../../backend/tests/test_search_and_rules.py) checks query tokenization, keyword and embedding ranking, filters, preview ranking, Portal-down fallback, and merging of confident versus uncertain extracted conditions. `respx` intercepts Portal HTTP; embeddings, similarity results, and structured LLM output are monkeypatched. It also checks condition extraction caching and untrusted-text wrapping.
- [`test_portal.py`](../../backend/tests/test_portal.py) parses the checked-in `fixtures/portal_search.json` response, including status/deadline and section parsing, current-call filtering, and pagination. `respx` supplies responses and a 503 failure; the database cache prevents repeat requests in the test. It validates parsing and response handling, not Portal uptime.
- [`test_api.py`](../../backend/tests/test_api.py) uses `httpx.AsyncClient` with `ASGITransport` to exercise the FastAPI application in-process, without a TCP server. It covers model metadata, workspace creation and patching, eligibility after a change, target options, and shaped errors for an unknown field or absent workspace.
- [`test_call_scope.py`](../../backend/tests/test_call_scope.py) protects call isolation: switching calls shelves and restores call-bound agent results, answers, and work packages; chat thread ids and memories are call-scoped; and knowledge search excludes a different call's documents while retaining non-call sources. It includes API target-switch behavior as well as domain/helper checks.
- [`test_preview.py`](../../backend/tests/test_preview.py) runs actions without an LLM key and verifies the preview event and deterministic templates for ideas and chat, an eight-part Pager, and key-question answers. This is an offline fallback contract, not generated-model quality.
- [`test_v02_backend.py`](../../backend/tests/test_v02_backend.py) covers planner deadlines and budget rules, OpenAlex/arXiv parsing and organization filtering, RAG chunking/deduplication/workspace visibility, tool invocation, and a scripted agent graph that handles a tool result. External responses and model behavior are supplied or faked.
- [`test_v03_backend.py`](../../backend/tests/test_v03_backend.py) protects proposal scoring and recommendations, accepted Pager reuse, injection guarding, and action-rate limiting; model-dependent guard output is stubbed.
- [`test_v10_backend.py`](../../backend/tests/test_v10_backend.py) checks generated work-plan application, partner mapping and duration bounds, and detail/impact checks for missing deliverables, effort, result links, or KPI targets.
- [`test_v15_backend.py`](../../backend/tests/test_v15_backend.py) checks call-brief parsing and caching, preservation of named regulations, the `read_call_section` and project-list tools, per-call project-list visibility/reindexing, one bounded self-check retry, idea assessment, and its preview-mode API action. Fake structured outputs and model objects isolate graph behavior.

For any test using HTTP doubles or monkeypatches, a pass means the code behaved as expected for the supplied response/data. It does not establish third-party uptime, uncaptured network behavior, or real-model quality.

## Frontend checks and browser journeys

[`frontend/package.json`](../../frontend/package.json) defines `npm run lint` (ESLint) and `npm run build` (`next build`); Playwright is a development dependency but has no package test script, so invoke it with `npx playwright test`. TypeScript can be checked separately using `npx tsc --noEmit` (also documented in the root README). These checks do not test UI-to-API behavior.

The browser specs are a mixture of app-backed interactions and live agent calls:

- [`v01.spec.ts`](../../frontend/e2e/v01.spec.ts) checks the overview model selector, a live-call search-to-eligibility journey, and eligibility changing after partner removal. The search may depend on Portal and configured model services; preview mode may apply when the API lacks an LLM key.
- [`v02.spec.ts`](../../frontend/e2e/v02.spec.ts) checks planner, preparation, and funding-rule UI without AI, as well as live idea, impact-plan, and work-plan generation.
- [`v03.spec.ts`](../../frontend/e2e/v03.spec.ts) checks live Pager drafting, evaluator scoring and acceptance. Its off-topic guard test invokes the configured guard-model path, so do not treat it as a fully mocked browser test.
- [`v11.spec.ts`](../../frontend/e2e/v11.spec.ts) checks clipboard sharing and availability of the impact-chat UI, not a generated chat reply.
- [`v14.spec.ts`](../../frontend/e2e/v14.spec.ts) checks that planning results disappear on switching calls and return when switching back; it seeds the workspace through the API.
- [`v15.spec.ts`](../../frontend/e2e/v15.spec.ts) exercises adding/removing a project-list entry in the selected call and a live idea-assessment flow. The former still needs the application services but no model call; the latter requires a functioning configured agent/model path.

[`frontend/playwright.config.ts`](../../frontend/playwright.config.ts) uses `E2E_BASE_URL` or `http://localhost:3000`, sets a 120-second default timeout, captures screenshots and traces on failure, and writes list and HTML reports to `e2e-report`. It does not launch the frontend or backend and does not mock their APIs. Start both services yourself. Browser failures can reflect unavailable services, credentials, live integrations, latency, or changed model output as well as a UI regression; use the trace and isolate the dependency before interpreting the result.

## Optional model evaluation

[`backend/eval/run.py`](../../backend/eval/run.py) is a live-dependent evaluation task, not part of pytest. Run it with the `eval` dependency group and a valid `OPENROUTER_API_KEY`. A full run expects two named calls already present in the database cache (the app must search them first), indexes them for RAG, and evaluates ten reference-answer questions using Ragas faithfulness, answer relevancy, context precision, and context recall. It also tests tool selection and key argument extraction in eleven scenarios, and collects first/final evaluator scores from recorded workspace drafting rounds. The `--tools-only` option reuses prior RAG results from `docs/eval-results.json` and reruns the tool scenarios.

The runner writes `docs/evaluation-report.md` and `docs/eval-results.json`. It calls configured OpenRouter chat and embedding models; output depends on model behavior, service availability, cached calls, reference answers, and existing workspace history. Use the report to compare quality on these examples and investigate regressions, not as a deterministic offline gate or guarantee of all agent answers.

## Focused validation workflow

Run backend commands from `backend/` and frontend commands from `frontend/`. Start with the narrowest check that covers the changed boundary and widen when a change crosses layers. Pytest and Ruff are backend development dependencies; `uv sync` installs them unless development dependencies are excluded. Frontend lint/build are npm scripts; TypeScript and Playwright are invoked with `npx`.

| Change area | Narrow check | Broader check when warranted |
|---|---|---|
| Eligibility rules or call-condition handling | `uv run pytest tests/test_eligibility.py` and/or `uv run pytest tests/test_search_and_rules.py` | `uv run pytest` if routes or other agents also depend on the change |
| Portal parsing, cache, fallback, or search ranking | `uv run pytest tests/test_portal.py tests/test_search_and_rules.py` | Browser search journey to validate the configured live path |
| Call switching, scoped memories, or call-filtered search | `uv run pytest tests/test_call_scope.py` | Full suite and `v14.spec.ts` if the visible workspace behavior changed |
| Preview behavior | `uv run pytest tests/test_preview.py` | Browser flow with the API deliberately running without an LLM key if validating UI fallback |
| API routes or persistence | `uv run pytest tests/test_api.py` | Full backend suite; browser test for changed UI/API interactions |
| Call brief, project list, idea assessment, or self-check | `uv run pytest tests/test_v15_backend.py` | `npx playwright test e2e/v15.spec.ts` for the relevant rendered flow |
| Planner, RAG, tools, drafting, or guard | Relevant `test_v02_backend.py`, `test_v03_backend.py`, or `test_v10_backend.py` | `uv run pytest` plus an appropriate live browser journey for cross-boundary changes |
| Python style | `uv run ruff check` and `uv run ruff format --check` | — |
| Frontend types, lint, or production compilation | `npx tsc --noEmit`, `npm run lint`, or `npm run build` | `npx playwright test` for rendered behavior |
| Model quality or tool choice | `uv run --group eval python -m eval.run` | Inspect report and raw results; ensure cached calls, database, and credentials are ready |

For browser tests, start the API with `uv run python -m app` in `backend/`, then the frontend with `npm run dev` in `frontend/`; run `npx playwright test` from `frontend/`. The API entrypoint binds to `127.0.0.1:8000`; the frontend's default API URL and setup are documented in the [README](../../README.md). Set `E2E_BASE_URL` for a frontend hosted elsewhere. Prefer a focused pytest file plus the relevant static check for fast feedback; reserve the full suite and live browser/evaluation runs for changes that touch those contracts.

For runtime ownership and integration boundaries, see [System Boundaries and Request Architecture](../architecture/system-boundaries.md), [Agent Runtime](../architecture/agent-runtime.md), [external data sources](../integrations/external-data-sources.md), and the [quickstart](../quickstart.md).
