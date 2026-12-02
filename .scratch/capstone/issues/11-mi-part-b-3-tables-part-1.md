# 11: Management and Implementation in Part B section 3, part 1

**Spec:** `.scratch/capstone/spec.md`

**What to build:** The work plan becomes a typed model mirroring Horizon Europe Part B section 3, with old Workspaces migrated on load (unknown rows kept aside and reported). Editable tables: 3.1a list of work packages (number, title, lead, person-months, start, end), 3.1b work package descriptions (objectives, tasks, partner roles), 3.1c deliverables (number, name, WP, lead, type, dissemination level, due month), 3.1d milestones (number, name, WPs, due month, means of verification). Gantt and duration kept. Planner checks for these tables.

**Blocked by:** 04: Validated agent data and robust planner checks, 06: Split the planning page

**Status:** ready-for-agent

- [ ] Test: an old Workspace's work packages, deliverables and milestones appear in the new tables
- [ ] Test (pure rules): WP without deliverable, months outside the duration, deliverable without WP are flagged
- [ ] Playwright: edit each table, autosave, reload and see the edits

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C2: migrated work plans always save again; replace StoredWorkPlan rows in agent_data.py and update the schema sync test (work packages, deliverables, milestones)
- [ ] C3: due months stored as numbers
- [ ] C5: migration and the Impact repair also cover results shelved for other calls (by_call)
- [ ] C6: context.py reads the work plan and Impact plan through the typed models
- [ ] C8: a refused table edit names its table, row and column (Playwright)
- [ ] C13: the planning context holds only shared values; tab-only state lives in its tab
- [ ] C23: when the browser refuses storage, the toast says a reload loses unsaved edits, and leaving warns
