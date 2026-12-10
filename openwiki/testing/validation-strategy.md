---
type: testing strategy
title: Validation Strategy
description: Explains how backend tests, frontend unit and browser journeys, failure-path checks, and recorded or live evaluation suites protect behavioral and safety invariants. Distinguishes offline evidence from checks that require running services, credentials, or live model behavior.
tags: [testing, validation, pytest, vitest, playwright, evaluation]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-e0e0ac836756d2db89fd8f4f
    resource: repo://backend/eval/live.py
  - id: openwiki-source-12f2c33a5fe7e34ce5cdc9c4
    resource: repo://backend/eval/replay.py
  - id: openwiki-source-281a2547aa68fe98931a19e6
    resource: repo://backend/eval/run.py
  - id: openwiki-source-a835361dff78eec2141198b8
    resource: repo://backend/eval/suites.py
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
  - id: openwiki-source-7c44300c646a42f0c479e29b
    resource: repo://backend/tests/test_evals.py
  - id: openwiki-source-0695d564f671bc0e5897231d
    resource: repo://backend/tests/test_failure_paths.py
  - id: openwiki-source-6ded07fc21ef1795168a844f
    resource: repo://backend/tests/test_portal.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-8805376ddddfcc1357588a7b
    resource: repo://backend/tests/test_safeguards.py
  - id: openwiki-source-4dc09bbaca244759f710e7bc
    resource: repo://backend/tests/test_search_and_rules.py
  - id: openwiki-source-2559ac7a0986deb6cc3324c0
    resource: repo://backend/tests/test_startup_matches.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-908bad806ebc8e72d29e6149
    resource: repo://backend/tests/test_v03_backend.py
  - id: openwiki-source-a56838ed35ce9e89d7d0d492
    resource: repo://backend/tests/test_v10_backend.py
  - id: openwiki-source-3ac17dafb75eec50d34cea93
    resource: repo://backend/tests/test_v15_backend.py
  - id: openwiki-source-bc30ab8c0dfcf13dbb947e96
    resource: repo://frontend/e2e/fixtures.ts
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
  - id: openwiki-source-9bcffbb22f10a8c1ab3dc955
    resource: repo://frontend/e2e/v23.spec.ts
  - id: openwiki-source-1047363cf615000e4c9bb694
    resource: repo://frontend/package.json
  - id: openwiki-source-2090dca405aa9c3acd6c7ff8
    resource: repo://frontend/playwright.config.ts
  - id: openwiki-source-00aa66d59e783c392e959743
    resource: repo://frontend/src/lib/useReportedLoad.test.ts
  - id: openwiki-source-1d581b0a43d33a40ea0876c7
    resource: repo://frontend/vitest.config.mts
  - id: openwiki-source-23775c3de52f3ab95a13cb8b
    resource: repo://README.md
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Validation Strategy

## Layers and boundaries

Use the layer that exercises the changed contract. Backend pytest covers domain rules, persistence, API behavior, agent control flow, and recorded regression cases. Frontend Vitest exercises shared UI hooks in isolation; Playwright exercises authenticated browser journeys against running services. Ruff, ESLint, TypeScript, and the production build check source quality or compilation rather than runtime behavior. Two separate evaluation paths assess AI behavior: a recorded regression suite replayed during pytest, and optional live evaluation commands that call real providers.

An offline pass is not evidence of third-party uptime or live-model quality. Fixtures, monkeypatches, HTTP interception, or recorded answers establish behavior for the inputs they supply; live journeys and evaluations have provider, network, credential, latency, and model-output dependencies.

```mermaid
flowchart TD
    Change["Code change"] --> Backend["Backend pytest"]
    Backend --> Behaviors["Rules, APIs, persistence, failure paths"]
    Backend --> Replay["Recorded model and tool regression cases"]
    Change --> FrontUnit["Vitest hook tests"]
    Change --> Static["Ruff, ESLint, TypeScript, build"]
    Change --> Browser["Playwright projects"]
    Browser --> Deterministic["Deterministic journeys with controlled answers"]
    Browser --> Live["Live-tagged journeys"]
    Live --> Services["Running app and external services"]
    Change --> Eval["Optional live evaluation"]
    Eval --> Providers["OpenRouter, embeddings, external tools"]
    Eval --> Report["Scores, criteria and regression report"]
```
*The diagram separates fast offline checks and recorded replays from browser and evaluation paths that can depend on live services.*

## Backend pytest: fixtures, contracts, and failure behavior

The pytest configuration in [`backend/pyproject.toml`](../../backend/pyproject.toml) discovers tests in `tests`, uses automatic async mode, sets session-scoped event-loop scopes, and imposes a 90% coverage threshold on the ordinary run. The session-scoped autouse fixture in [`backend/tests/conftest.py`](../../backend/tests/conftest.py) clears OpenRouter and LangSmith credentials and the configured database URL. Its `db` fixture starts temporary embedded PostgreSQL/pgvector; tests that request `clean_db` truncate application tables, including workspace, cache, call, user, and startup-matching data. `signed_in_client` registers a fresh user and calls the FastAPI app in-process with HTTPX `ASGITransport`; it does not require a TCP server. The `llm_on` fixture sets a dummy key, not a live provider connection. Windows selects a psycopg-compatible selector event loop.

Tests are organized around behavior and controlled boundaries, rather than requiring live integrations:

- [`test_eligibility.py`](../../backend/tests/test_eligibility.py) protects deterministic consortium, country, partner-type, Gender Equality Plan, deadline, missing-data, and warning rules. Keep these rule assertions distinct from probabilistic extraction of call-specific conditions.
- [`test_search_and_rules.py`](../../backend/tests/test_search_and_rules.py) checks tokenization, ranking and filters, keyword-only preview ranking, Portal-down fallback, condition merging, extraction caching, and the treatment of call text as untrusted data. Controlled embeddings and structured model results mean these tests verify the application response to supplied outputs, not real model quality.
- [`test_portal.py`](../../backend/tests/test_portal.py) uses a checked-in Portal response and `respx` interception to test parsing and status/deadline handling, four-page pagination, PostgreSQL cache reuse, and a 503 response without contacting the live Portal.
- [`test_api.py`](../../backend/tests/test_api.py) exercises the app in-process: model metadata, workspace creation and patching, eligibility after a change, target choices, and shaped input/authorization errors.
- [`test_call_scope.py`](../../backend/tests/test_call_scope.py) protects call isolation: target changes shelve and restore call-bound results, answers, and work packages; chat threads and memories are scoped to a call; and knowledge search excludes documents belonging to another call.
- [`test_preview.py`](../../backend/tests/test_preview.py) checks deterministic, template-based action output and the preview event when no LLM is configured. It covers ideas and chat, a Pager draft, and key-question answers. Preview results are a fallback contract, not generated-model quality.
- [`test_safeguards.py`](../../backend/tests/test_safeguards.py) tests safety guard failure-closed behavior, tool allowlists, a shared eight-call-per-run budget (including parallel calls), and input-length caps through the API. For example, if a guard cannot check a chat message, the agent is not offered tools; actions that require a successful check are refused. These checks use fakes to make the failure explicit.
- [`test_failure_paths.py`](../../backend/tests/test_failure_paths.py) checks more than error messages: malformed model output after its bounded retry becomes an incomplete-answer event; external failures reach the caller; paused drafting can be accepted, revised, terminated, retried after a failed resume, or rejected as gone; a changed call invalidates the run and removes its checkpoint; and a dropped stream must not leak agent context. It also tests checkpoint cleanup under delayed writes and a real HTTP-client disconnect against a local server.
- [`test_model_checks.py`](../../backend/tests/test_model_checks.py) checks catalogue and model-health behavior with mock transports and fake models, including recovery retries, fallback notices, malformed output, and the no-fallback safety check.
- [`test_startup_matches.py`](../../backend/tests/test_startup_matches.py) supplies recorded Portal, OpenAlex, and LLM responses to exercise match ranking, persistence and per-user isolation, privacy filtering, and failure behavior. Coverage includes guard refusal or outage, Portal outage, malformed explanations, per-user limits, and the tool budget/allowlist.
- [`test_v02_backend.py`](../../backend/tests/test_v02_backend.py), [`test_v03_backend.py`](../../backend/tests/test_v03_backend.py), and [`test_v10_backend.py`](../../backend/tests/test_v10_backend.py) protect planning and budget rules, RAG and tool flow, Pager drafting/scoring, work-plan application, and impact/detail validation.
- [`test_v15_backend.py`](../../backend/tests/test_v15_backend.py) covers call brief parsing and caching, call-section and project-list tools, call-scoped project-list visibility, bounded self-check retry, idea assessment, and preview behavior. [`test_v16_backend.py`](../../backend/tests/test_v16_backend.py) protects call-stated TRL precedence, parsing, and planning context.

### Recorded regression cases in the normal test run

[`test_evals.py`](../../backend/tests/test_evals.py) is part of ordinary pytest, not the separate live evaluation command. It enumerates recorded cases across eight AI-behavior suites in [`backend/eval/suites.py`](../../backend/eval/suites.py): search ranking, RAG answers, tool choice, drafts, work plans, budget justifications, startup matching, and ideas/citation grounding. Each case resets its database state, runs the application's own path, and compares measured criteria against the saved case metrics.

[`backend/eval/replay.py`](../../backend/eval/replay.py) temporarily replaces model calls, tool calls, embeddings, and selected external-data boundaries with their saved answers. The recording preserves call order (or matches parallel tool answers by name and arguments), and replays embeddings from stored vectors. Replay restores the original functions when its context exits. If changed code asks for an answer or embedding that the recording does not contain, it raises `ReplayMismatch` and directs the maintainer to re-record the case; a missing recording is not silently treated as a pass. This makes normal regression testing offline and repeatable while still running application code, but it does not remeasure current model behavior.

## Frontend unit checks and browser journeys

[`frontend/package.json`](../../frontend/package.json) defines `npm test` for Vitest plus lint and production-build scripts. [`frontend/vitest.config.mts`](../../frontend/vitest.config.mts) runs `src/**/*.test.{ts,tsx}` in jsdom. The current shared-hook suite, [`useReportedLoad.test.ts`](../../frontend/src/lib/useReportedLoad.test.ts), covers loading, errors and retry, debounce, polling, disabled loads, stale/overtaken responses, and behavior after component unmount. Use it when changing shared load/step error handling; this small unit suite does not substitute for rendered end-to-end coverage. Type-check separately with `npx tsc --noEmit`.

[`frontend/e2e/fixtures.ts`](../../frontend/e2e/fixtures.ts) automatically registers a fresh user for journeys using the standard fixture, through the Next `/api` proxy so the browser page and request fixture share authentication. Live-dependent tests use its `LIVE` tag. The Playwright projects in [`frontend/playwright.config.ts`](../../frontend/playwright.config.ts) split non-live tests into `deterministic` and `@live` tests into a serial `live` project, which depends on deterministic tests and retries once. The configuration sets `E2E_BASE_URL` or `http://localhost:3000`, a 120-second default timeout, and failure screenshots/traces; it does not start app servers or globally mock the API.

Representative coverage includes:

- [`v01.spec.ts`](../../frontend/e2e/v01.spec.ts): overview model selector, search-to-eligibility journey, and eligibility changing when a partner is removed. The search path is live-dependent.
- [`v02.spec.ts`](../../frontend/e2e/v02.spec.ts) and [`v03.spec.ts`](../../frontend/e2e/v03.spec.ts): non-AI planning/funding UI plus live ideas, impact/work-plan generation, Pager review and acceptance, and guard/refusal behavior.
- [`v14.spec.ts`](../../frontend/e2e/v14.spec.ts) and [`v15.spec.ts`](../../frontend/e2e/v15.spec.ts): call-scoped planning results, project-list add/remove, and live idea assessment.
- [`v23.spec.ts`](../../frontend/e2e/v23.spec.ts): injected failed API responses exercise visible typed errors, preserved edits, Retry behavior for autosave and agent requests, and correction of invalid edits. This verifies frontend recovery behavior under controlled failures, not backend fault handling.
- Later journey specs cover startup shortlisting and workspace creation, authenticated share/invite guidance, proposal labeling, and rendered planning/budget details; select the focused spec for the UI contract that changed.

Live browser tests still need app services and may call a model or external service; the deterministic project avoids tagged live journeys and their costs, but it still needs the application available. Start the API with `uv run python -m app` in `backend/` (it binds `127.0.0.1:8000`) and the frontend with `npm run dev` in `frontend/`, then run `npx playwright test` from `frontend/`. Configure `E2E_BASE_URL` when the frontend is hosted elsewhere. Public-demo authentication rate limits may need a higher `REQUESTS_PER_ADDRESS` value for repeated test registration. Browser failures can reflect unavailable services, credentials, latency, or changed model output as well as a UI regression; inspect the trace and isolate the dependency before interpreting the result.

## Separate optional live evaluations

Two commands serve different purposes and should not be confused:

1. [`backend/eval/run.py`](../../backend/eval/run.py), invoked as `uv run --group eval python -m eval.run`, writes an AI evaluation report and raw results. It requires `OPENROUTER_API_KEY`; a full run also expects two named calls already cached in the database, indexes them, evaluates ten reference-answer questions with Ragas, runs eleven tool-selection/argument scenarios, and reports recorded workspace evaluator rounds. `--tools-only` reuses RAG results from `docs/eval-results.json` and reruns tool scenarios.
2. [`backend/eval/live.py`](../../backend/eval/live.py), invoked as `uv run --group eval python -m eval.live`, re-records the regression cases with real models, embeddings, and tools using a temporary database. It can be narrowed to suites or a case. It scores with the app's Evaluator model and a second provider, updates recordings and the evaluation report, and compares results with saved criteria and the previous run.

The second command feeds the records that ordinary `pytest` later replays; the first command is a separate Ragas/tool/evaluator-round report. Both are live-dependent and their numbers depend on model, provider, call data, and the chosen cases. Treat them as evaluation evidence for those examples, not as deterministic gates or guarantees for all answers. Inspect results below criteria or against a prior run before relying on them.

## Focused validation workflow

Run backend commands from `backend/` and frontend commands from `frontend/`. Start with the smallest relevant test, then widen when a change crosses boundaries. Since the ordinary pytest command enforces a 90% coverage floor, use `--no-cov` when a focused test invocation should not be judged against the whole-suite coverage threshold.

| Change area | Narrow check | Broader check when warranted |
|---|---|---|
| Eligibility rules or call-condition handling | `uv run pytest tests/test_eligibility.py` and/or `uv run pytest tests/test_search_and_rules.py` | `uv run pytest` if routes or other agents depend on the change |
| Portal parsing, cache, fallback, or ranking | `uv run pytest tests/test_portal.py tests/test_search_and_rules.py` | `npx playwright test e2e/v01.spec.ts --project=live --no-deps` for the configured live path |
| Call switching, scoped memory, or call-filtered search | `uv run pytest tests/test_call_scope.py` | Full suite and `npx playwright test e2e/v14.spec.ts` if visible behavior changed |
| Preview behavior | `uv run pytest tests/test_preview.py` | A browser journey with the API deliberately running without an LLM key, if validating UI fallback |
| API routes or persistence | `uv run pytest tests/test_api.py` | Full backend suite; relevant browser coverage for changed UI/API behavior |
| Guard, tool allowlist, rate limit, or model fallback | `uv run pytest tests/test_safeguards.py tests/test_model_checks.py` | Add affected action/API tests; use live validation only for provider configuration |
| Run failure, pause/resume, disconnect, or checkpoint lifecycle | `uv run pytest tests/test_failure_paths.py --no-cov` | Full suite for graph/API changes; relevant browser path for visible recovery |
| Startup matching, privacy, or integration fallback | `uv run pytest tests/test_startup_matches.py --no-cov` | Full suite and relevant `@live` startup journey for the external path |
| Recorded AI behavior or changed prompts/tools | `uv run pytest tests/test_evals.py` | `uv run --group eval python -m eval.live <suite>` to re-record and compare current live behavior |
| Frontend shared loading/error hooks | `npm test` | `npx tsc --noEmit`, lint/build, and relevant browser journey |
| Frontend error display and retry | `npx playwright test e2e/v23.spec.ts` | `npm test`, `npx tsc --noEmit`, lint, and build |
| Python style | `uv run ruff check` and `uv run ruff format --check` | — |
| Frontend types, lint, or production compilation | `npx tsc --noEmit`, `npm run lint`, or `npm run build` | Playwright for rendered behavior |
| RAG, tool choice, draft quality, or evaluator measurements | `uv run --group eval python -m eval.run` | Inspect report/raw results and validate live regression cases with `eval.live` when relevant |

For full command and operational context, see the [quickstart](../quickstart.md). For runtime boundaries, see [Agent Runtime](../architecture/agent-runtime.md), [external data sources](../integrations/external-data-sources.md), and [agent actions and proposal drafting](../workflows/agent-actions-and-proposal-drafting.md).
