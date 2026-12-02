# 04: Validated agent data and robust planner checks

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Prefactor. Each allowed agent-data key has a Pydantic schema; writes are validated and malformed data is refused with a UserInputError. Planner checks (Impact, Management and Implementation) take validated models and never crash on incomplete rows; they report them instead.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Test: PATCH agent-data with a wrong shape for an allowed key -> clear UserInputError, nothing saved
- [ ] Test: a Workspace holding old malformed rows still loads the planner, with a finding about the bad rows
- [ ] Existing valid Workspaces load unchanged
