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
| C4 | Playwright not run after ticket 04 | 06 | | solved for 05 (d1554c0); 06 runs them again |
| C5 | Results saved for another call are repaired only when that call is reopened | 11 | | open |
| C6 | `context.py` reads the work plan as raw dicts | 11 | 13 | open |
| C7 | "Load, report with Retry, clear on success" repeated in 8 places | 06 | | open |
| L1 | Agent context may stay set when a client disconnects mid-run | after the capstone | 22 | later |
| L2 | Restricted runs and the tools node rely on implicit assumptions | after the capstone | 13, 17, 22 | later |
| L3 | Safeguard policy is spread over name sets and a path table | after the capstone | 13, 15, 17 | later |
| L4 | Fallback model gaps (streamed errors, silent paths, retries first) | 03 | | solved (03 follow-up) |
| L5 | Model check runs once and blocks startup up to 20 s | 03 | | solved (03 follow-up) |
| L6 | Search and Eligibility show an error twice (inline and toast) | after the capstone | 06, 21 | later |
| L7 | Reloading the whole Workspace after a work plan hides unsaved edits | after the capstone | 06, 11 | later |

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
passed alone; it passed in both later full runs. Still open for 06, which must run them again.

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

**Status:** open
