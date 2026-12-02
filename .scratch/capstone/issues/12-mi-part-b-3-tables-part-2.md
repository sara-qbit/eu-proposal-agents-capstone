# 12: Management and Implementation in Part B section 3, part 2

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Editable tables 3.1e critical risks (description, likelihood, severity, WPs, mitigation), 3.1f staff effort (person-months per partner per WP, totals), 3.1g subcontracting (partner, task, cost, justification), 3.1h purchase costs (partner, category, cost, justification; flagged when the form requires it), and 3.2 consortium capacity. Planner checks: partner without effort, WP lead without effort in own WP, risk without mitigation.

**Blocked by:** 11: Management and Implementation in Part B section 3, part 1

**Status:** ready-for-agent

- [ ] Test (pure rules): each new check fires on a minimal bad example and not on a good one
- [ ] Test: old effort and risks data are migrated
- [ ] Playwright: fill each table, autosave, reload

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C2: migrated effort and risks always save again; update agent_data.py and the schema sync test
- [ ] C8: a refused table edit names its table, row and column (as in 11)
