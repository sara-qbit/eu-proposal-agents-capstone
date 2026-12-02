# 06: Split the planning page

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Prefactor. The planning page becomes one component per tab plus hooks for data loading, autosave and Actions, with no change in behaviour or texts.

**Blocked by:** 05: Visible errors and retry in the frontend

**Status:** ready-for-agent

- [ ] Every planning tab looks and behaves as before (existing Playwright journeys green)
- [ ] No single planning component is longer than about 200 lines
- [ ] Autosave and error handling from 05 are shared through hooks

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C4: existing Playwright journeys green, including e2e/v14
- [ ] C7: one hook for "load, report the error with Retry, clear it on success" (repeated in 8 places by 05)
- [ ] C9: the no-silent-catch lint rule also catches a comment-only `catch` block
- [ ] C10: refs for Retry updated in an effect, not during render (`useAgent`, Search page)
