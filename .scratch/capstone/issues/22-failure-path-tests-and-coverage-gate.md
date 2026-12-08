# 22: Failure-path tests and coverage gate

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Tests proving the failure paths: LLMOutputError after the last retry, ExternalAPIError reaching the user with its message, Evaluator terminate and revise edge cases, resume after an interrupt. A coverage gate in the test command; the threshold level is in the agreed cut order.

**Blocked by:** 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Status:** done (backend scope chosen by the user on 2026-12-08; coverage threshold 90%)

- [x] Each failure path has a test through the API (`backend/tests/test_failure_paths.py`)
- [x] The test command fails below the coverage threshold (`--cov-fail-under=90` in `backend/pyproject.toml`)

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C14 (moved to 25): Vitest unit tests for the shared frontend hooks (`useReportedLoad`, `useReportedStep`, `useLatest`)
- [x] C15: agent context is always reset when a client disconnects mid-run (test closes a run mid-stream)
- [ ] C22 (moved to 25): live Playwright journeys run apart with one worker; deterministic journeys never fail from load
- [x] C43, C62, C67, C68 solved; C37, C39, C45 moved to 25; new C69 (25), C70 (23)
