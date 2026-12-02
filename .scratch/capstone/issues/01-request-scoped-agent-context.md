# 01: Request-scoped agent context

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Prefactor. The agent context used by tools and graphs belongs to one request/run and is cleared when the run ends, so state never leaks between runs and memory does not grow without limit (replaces the process-global context dictionary).

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Two concurrent Actions on different Workspaces never see each other's context (test through the API)
- [x] After a run (success, error or interrupt) no context for it remains
- [x] Paused runs (drafting review, arXiv consent) still resume correctly
- [x] All existing tests stay green
