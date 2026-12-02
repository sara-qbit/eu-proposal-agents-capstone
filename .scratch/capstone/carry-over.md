# Carry-over: every open problem and when it will be solved

Every open problem found while doing a ticket, in one table:
- **C items** will be solved by a later capstone ticket (the owner). Details are below.
- **L items** will be solved after the capstone is finished. Details are in `later.md`. They are listed
  here so that a ticket touching the same code notices them ("Related tickets").

**Routine:** when a ticket **starts**, list the items whose owner or related ticket is that ticket, and
plan the C items into the work. When a ticket **finishes**, check each of those items again: mark it
solved (with the commit), or move it to the ticket that now owns it and say why. For L items, say whether
the ticket made them better, worse or no different. Also add any new open problem the ticket leaves.

| # | Problem | Owner | Related tickets | Status |
|---|---|---|---|---|
| C1 | Refused agent-data edit is lost without a message | 05 | | solved (d1554c0) |
| C2 | Old broken work plan can block saves | 11, 12 | | open |
| C3 | Month typed as text is stored as text | 11 | | open |
| C4 | Playwright not run after ticket 04 | 06 | | solved (0e463a6) |
| C5 | Results saved for another call are repaired only when that call is reopened | 11 | | open |
| C6 | `context.py` reads the work plan as raw dicts | 11 | 13 | open |
| C7 | "Load, report with Retry, clear on success" repeated in 8 places | 06 | | solved (0e463a6) |
| C8 | A refused edit's toast does not name the refused field | 11 | 12 | open |
| C9 | The no-silent-catch lint rule misses a comment-only `catch` block | 06 | | solved (0e463a6) |
| C10 | Refs are updated during render (`useAgent`, Search page) | 06 | | solved (0e463a6) |
| C11 | Loading the call (save, eligibility, targets) is written three times | 14 | 21 | open |
| C12 | Search page and the saved-model check still report errors by hand | 21 |  | open |
| C13 | The planning context is one wide object every tab reads | 11 | 12, 14 | open |
| C14 | The shared frontend hooks are tested only through Playwright | 22 |  | open |
| L1 | Agent context may stay set when a client disconnects mid-run | after the capstone | 22 | later |
| L2 | Restricted runs and the tools node rely on implicit assumptions | after the capstone | 13, 17, 22 | later |
| L3 | Safeguard policy is spread over name sets and a path table | after the capstone | 13, 15, 17 | later |
| L4 | Fallback model gaps (streamed errors, silent paths, retries first) | 03 | | solved (03 follow-up) |
| L5 | Model check runs once and blocks startup up to 20 s | 03 | | solved (03 follow-up) |
| L6 | Search and Eligibility show an error twice (inline and toast) | after the capstone | 06, 21 | later |
| L7 | Reloading the whole Workspace after a work plan hides unsaved edits | after the capstone | 06, 11 | later |
| L8 | Playwright journeys can fail for reasons outside the code (parallel load, live model) | after the capstone | 06, 11, 12, 14, 22 | later |
| L9 | In private browser mode a reload loses unsaved edits without a warning | after the capstone | 06 | later |

## C1: Refused agent-data edit is lost without a message

**Found in:** 04: Validated agent data (review)

**Problem:** since ticket 04, `PATCH /agent-data` refuses malformed edits with a 422. The planning page
ignores failed saves (`.catch(() => {})` in `setAgentData` and `saveAgentData` in
`frontend/src/app/planning/page.tsx`), so the edit stays on screen while the server keeps the old value.
Retry alone cannot fix a refused edit: sending the same data again is refused again.

**Solve in 05:** a refused edit (422 `user_input_error`) shows the server's message and tells the user to
change the data; it is not offered only as "Retry".

**Status:** solved in d1554c0. The toast shows the server's message and "Change it, then save or ask
again", without Retry. The refused key is set aside (the backend names it in `field`), so other edits keep
saving; the toast clears once the user changes it and it is accepted. Tests: e2e/v23 (refused agent-data
edit; refused edit does not block other edits).

## C2: Old broken work plan can block saves

**Found in:** 04: Validated agent data (review)

**Problem:** the page sends the whole work plan on every save (effort table, governance). A work plan saved
by an older version with a broken row is refused on every save until the agent writes a new one. The
Planner reports it ("Some saved Management and Implementation rows could not be read") and does not crash.
Ticket 04 repaired only the Impact table (`repair_impact_plan` in `backend/src/app/domain/agent_data.py`).

**Solve in 11 and 12:** migrating old Workspaces on load ("unknown rows kept aside and reported") covers
this: a migrated work plan always saves again. Replace `StoredWorkPlan` and its row models in
`agent_data.py` with the new section 3 models, and update the schema sync test in
`backend/tests/test_agent_data.py`. 11: work packages, deliverables, milestones. 12: effort, risks.

**Status:** open

## C3: Month typed as text is stored as text

**Found in:** 04: Validated agent data (review)

**Problem:** edits are saved as sent, so `{"month": "3"}` passes the check (lax mode) and is stored as
text. The Planner reads it correctly.

**Solve in 11:** the typed deliverable and milestone tables store due months as numbers.

**Status:** open

## C4: Playwright not run after ticket 04

**Found in:** 04: Validated agent data

**Problem:** ticket 04 changed only the backend, so Playwright was not run. `e2e/v14.spec.ts` saves ideas
through `PATCH /agent-data` and must still pass with the new checks.

**Solve in 05 and 06:** both run the existing Playwright journeys; confirm v14 is green.

**Status:** solved for 05 (d1554c0): all 17 journeys green, v14 included. Note: in the first baseline run
v14 failed once under parallel load (the target PATCH never reached the log while live LLM tests ran) and
passed alone; it passed in both later full runs.

Solved for 06 (0e463a6): three full runs. Run 2 was 17/17 green. Runs 1 and 3 were 16/17: v14 failed under
parallel load while the live LLM journeys ran ("other call is saved" not visible within 5 s). v14 then
passed alone (1/1, then 5/5 repeated) and 27/27 repeated alongside every non-live journey in parallel. No code
path of the split touches the call switch v14 checks. The failures belong to L8, which now happens more often
than in 05 (2 of 3 full runs instead of 1 of 3).

## C5: Results saved for another call are repaired only when that call is reopened

**Found in:** 04: Validated agent data

**Problem:** results of other calls are kept in `agent_data["by_call"]`. The Impact repair runs on the
top-level data when a Workspace loads, so a shelved table is repaired only after the user switches back
to that call and the Workspace loads again. Nothing crashes meanwhile.

**Solve in 11:** the work plan migration must also cover shelved results (on load, or when `switch_call`
restores them). Do the same for the Impact repair.

**Status:** open

## C6: `context.py` reads the work plan as raw dicts

**Found in:** 04: Validated agent data (standards review)

**Problem:** `build_context` in `backend/src/app/agents/context.py` reads `impact_plan` and `work_plan` as raw
dicts. It skips bad rows, so it does not crash, but there are two ways to read the same data.

**Solve in 11:** when the work plan becomes a typed model, read it through that model in `context.py` too
(and the Impact plan through `StoredImpactPlan`).

**Status:** open

## C7: "Load, report with Retry, clear on success" repeated in 8 places

**Found in:** 05: Visible errors and retry (standards review)

**Problem:** ticket 05 wired every load to the error toast with the same shape: a `reload` counter state,
`try { …; dismiss(key) } catch (e) { report(key, title, e, () => setReload(n + 1)) }`, or a polled `load`
with then-dismiss / catch-report. It repeats in `planning/page.tsx` (call, planner, chats), `DraftPage.tsx`,
`eligibility/page.tsx`, `ProjectListPanel.tsx`, `MemoryPanel.tsx`, `UsageBadge.tsx` and `ModelSelector.tsx`.
Error keys are loose strings (two components once shared `"models"`).

**Solve in 06:** one hook (e.g. `useReportedLoad(key, title, load, deps)`) and one list of error keys, as
part of "Autosave and error handling from 05 are shared through hooks".

**Status:** solved in 0e463a6. `frontend/src/lib/useReportedLoad.ts` has `useReportedLoad` (debounce, polling,
Retry, drops results of overtaken loads; after an unmount a load still reports or clears its toast and Retry
still loads) and `useReportedStep` (one-off steps). Used in all 8 places. `frontend/src/lib/errorKeys.ts` lists
every key; `report`/`dismiss` accept only an `ErrorKey`. The Search page and the saved-model check still
report by hand (not in the 8 places): L11.

## C8: A refused edit's toast does not name the refused field

**Found in:** 05: Visible errors and retry (spec review)

**Problem:** a refused save (422 `user_input_error`) shows the server's message, but not the `field` the
backend names (`ApiError.field`). Today's messages usually name the field themselves ("'x' cannot be edited
here."), but nothing guarantees it. The typed section 3 tables of 11 and 12 add many more fields a user can
get wrong, each a row and column in a table.

**Solve in 11 (and 12 for its tables):** show which table, row and column was refused (in the toast, or by
marking the cell), and test it with a refused table edit in Playwright.

**Status:** open

## C9: The no-silent-catch lint rule misses a comment-only `catch` block

**Found in:** 05: Visible errors and retry (spec review)

**Problem:** the rule added in 05 (`frontend/eslint.config.mjs`) uses `no-empty`, which counts a block that
holds only a comment as not empty. `catch { /* ignore */ }` would pass lint and swallow the error. None
exists today.

**Solve in 06:** extend the rule (for example a `no-restricted-syntax` selector for `CatchClause` whose body
has no statements) while moving the error handling into shared hooks. Keep the intended fallbacks in
`readStorage`/`writeStorage`, which return a value.

**Status:** solved in 0e463a6. New selector `CatchClause > BlockStatement.body[body.length=0]`. Checked with a probe
file: a comment-only `catch` block and a comment-only `.catch(() => { … })` are refused, while a `catch` that
returns a fallback passes. The fallbacks in `readStorage`/`writeStorage` still pass.

## C10: Refs are updated during render (`useAgent`, Search page)

**Found in:** 05: Visible errors and retry (standards review)

**Problem:** `latest.current = { run, resume, busy }` in `frontend/src/lib/useAgent.tsx` and
`runRef.current = run` in `frontend/src/app/search/page.tsx` are assigned during render so that Retry calls
the latest function. It works, but React advises against writing refs during render.

**Solve in 06:** when the Action hook is extracted, update these refs in an effect (or use an event-callback
helper), for the Search page too. Behaviour stays the same; the v23 Retry journeys prove it.

**Status:** solved in 0e463a6. `useAgent` and the Search page set their refs in `useLayoutEffect`; the v23 Retry
journeys are green. `latestWs` in the Workspace provider (`workspace.tsx`) and on the planning page now use
the new `useLatest` helper (also a layout effect), which goes slightly beyond the two places named. Only a
child's layout effect that calls `update` could read an older Workspace; none exists.

## C11: Loading the call (save, eligibility, targets) is written three times

**Found in:** 06: Split the planning page (standards review)

**Problem:** "save the target, then load `/eligibility?model=` and `/targets`" appears in
`frontend/src/app/eligibility/page.tsx`, `frontend/src/components/DraftPage.tsx` and
`frontend/src/components/planning/usePlanningData.ts`. The call option type `{ id: string; label: string }[]`
is written out four times. A change to how a call loads must be made in three places.

**Solve in 14:** before the budget tab adds a fourth copy, write one `loadCall(ws, model)` helper and a `CallOption` type in `frontend/src/lib/api.ts`, and use them in all three places and in the budget tab.

**Status:** open (moved from L10 after ticket 06)

## C12: Search page and the saved-model check still report errors by hand

**Found in:** 06: Split the planning page (spec review)

**Problem:** C7 moved the 8 listed places onto `useReportedLoad`/`useReportedStep`. The Search page (its own
request counter and inline error, see L6) and the saved-model check in `frontend/src/lib/workspace.tsx` still
call `report`/`dismiss` by hand. They use the typed error keys, so nothing is loose, but the shape is repeated.

**Solve in 21:** while typing the Search view, move the Search page onto `useReportedLoad`/`useReportedStep` (keeping "only the latest search sets the results") and the saved-model check in `workspace.tsx` too. Fixing the Search page's double error (L6) belongs to the same change.

**Status:** open (moved from L11 after ticket 06)

## C13: The planning context is one wide object every tab reads

**Found in:** 06: Split the planning page (standards review)

**Problem:** `usePlanningState` in `frontend/src/components/planning/PlanningContext.tsx` returns about 30
values that change for different reasons: tab state, the "add a funded project" form, the "always fed" line,
save presets, plus pass-through values from `useWorkspace`. Tickets 11, 12 and 14 will add more, and each
change re-renders every tab.

**Solve in 11:** before adding the section 3 tables, keep only shared values in the context (Workspace, agent, call, Planner, chats); move tab-only state (the project form, `saveIdeaInputs`) into the tab that uses it; let tabs call `useWorkspace()` themselves. Tickets 12 and 14 then add their state to their own tab.

**Status:** open (moved from L12 after ticket 06)

## C14: The shared frontend hooks are tested only through Playwright

**Found in:** 06: Split the planning page (standards review)

**Problem:** `useReportedLoad`, `useReportedStep` and `useLatest` (`frontend/src/lib/useReportedLoad.ts`) now
carry the error handling of 8+ components: debounce, polling, Retry, overtaken loads, unmount. The frontend
has no unit test runner, so only the Playwright journeys (v23 and others) cover them. "Work test-first" names
pytest; adding a frontend test runner is a scope decision.

**Solve in 22:** add Vitest with React Testing Library to the frontend and test `useReportedLoad` (debounce, polling, Retry, overtaken loads, Retry after unmount), `useReportedStep` and `useLatest` with fake timers. Add the frontend tests to the checks in the README.

**Status:** open (moved from L13 after ticket 06)
