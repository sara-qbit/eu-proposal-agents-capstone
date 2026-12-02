# 01: Request-scoped agent context

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Prefactor. The agent context used by tools and graphs belongs to one request/run and is cleared when the run ends, so state never leaks between runs and memory does not grow without limit (replaces the process-global context dictionary).

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Two concurrent Actions on different Workspaces never see each other's context (test through the API)
- [ ] After a run (success, error or interrupt) no context for it remains
- [ ] Paused runs (drafting review, arXiv consent) still resume correctly
- [ ] All existing tests stay green
