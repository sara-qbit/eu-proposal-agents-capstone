# 06: Split the planning page

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Prefactor. The planning page becomes one component per tab plus hooks for data loading, autosave and Actions, with no change in behaviour or texts.

**Blocked by:** 05: Visible errors and retry in the frontend

**Status:** done (0e463a6)

- [x] Every planning tab looks and behaves as before (existing Playwright journeys green; v14 flaky under live load, see C4/C22)
- [x] No single planning component is longer than about 200 lines (largest: `views/plan/IdeaView.tsx`, 184)
- [x] Autosave and error handling from 05 are shared through hooks (autosave: `useWorkspace`/`useSaver`; loads and steps: `useReportedLoad`/`useReportedStep`; Actions: `useAgent` with the context's `saveLatest`)

## Carried over (see `.scratch/capstone/carry-over.md`)

- [x] C4: existing Playwright journeys green, including e2e/v14
- [x] C7: one hook for "load, report the error with Retry, clear it on success" (repeated in 8 places by 05)
- [x] C9: the no-silent-catch lint rule also catches a comment-only `catch` block
- [x] C10: refs for Retry updated in an effect, not during render (`useAgent`, Search page)
