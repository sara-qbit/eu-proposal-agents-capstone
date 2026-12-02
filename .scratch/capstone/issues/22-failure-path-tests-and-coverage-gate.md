# 22: Failure-path tests and coverage gate

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Tests proving the failure paths: LLMOutputError after the last retry, ExternalAPIError reaching the user with its message, Evaluator terminate and revise edge cases, resume after an interrupt. A coverage gate in the test command; the threshold level is in the agreed cut order.

**Blocked by:** 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Status:** ready-for-agent

- [ ] Each failure path has a test through the API
- [ ] The test command fails below the coverage threshold

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C14: Vitest unit tests for the shared frontend hooks (`useReportedLoad`, `useReportedStep`, `useLatest`)
- [ ] C15: agent context is always reset when a client disconnects mid-run (test closes a run mid-stream)
- [ ] C22: live Playwright journeys run apart with one worker; deterministic journeys never fail from load
