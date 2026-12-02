# 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Spec:** `.scratch/capstone/spec.md`

**What to build:** When the guard model is unavailable, a free-text message is refused or answered in a restricted run with no tools, never let through unchecked. Each graph declares its tool allowlist and the tool node rejects any other tool. The per-run tool budget (8 calls) is counted in graph state and enforced in code. Input length caps on every free-text field. Fetched text stays wrapped as untrusted data, but the security boundary is the allowlist and the budget, not the tags.

**Blocked by:** 01: Request-scoped agent context

**Status:** done (tests in `backend/tests/test_safeguards.py`)

- [x] Test: guard raises + injection-style message -> refused or tool-less answer, and no tool is called
- [x] Test: a model response asking for a tool outside the allowlist is rejected and reported
- [x] Test: a run that tries a 9th tool call is stopped and finalises with what it has
- [x] Test: over-length input returns UserInputError with a clear message
- [x] These limits hold while the guard is down
