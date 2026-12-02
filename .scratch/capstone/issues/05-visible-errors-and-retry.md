# 05: Visible errors and retry in the frontend

**Spec:** `.scratch/capstone/spec.md`

**What to build:** A shared error/toast component. Every save and Action call shows the typed error message (external service, invalid input, unusable model output) with a Retry. Autosave keeps unsaved edits until the save succeeds. No silent catch handlers remain in planning, drafts or panels.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Playwright: autosave fails (backend error) -> visible error, the edit is kept, Retry saves it
- [ ] Playwright: a failing planner or agent call shows its typed message and Retry
- [ ] No empty catch handlers remain in the frontend

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C1: a refused agent-data edit (422 user_input_error) shows its message and tells the user to change the data, not only Retry
- [ ] C4: existing Playwright journeys green, including e2e/v14 (saves ideas through PATCH /agent-data)
