# Later: issues to solve after the capstone is finished

Not part of tickets 01–28. Come back to these only once the capstone work is done and time remains.

## L1: Agent context may stay set when a client disconnects mid-run

**Found in:** 01: Request-scoped agent context (code review)

**Problem:** `agent_context()` in `backend/src/app/agents/context.py` resets the context variable in a
`finally`, inside `suppress(ValueError)`. If the client disconnects and the SSE generator is closed from
another context (for example by garbage collection), the reset raises `ValueError` and is silently
skipped. The context then stays set in the finished request's own context. No other request can see it,
so nothing leaks between runs, but it is an unlogged exception to "no context remains after a run".

**Possible fix:** log a warning when the reset is skipped. Close the generator explicitly in the SSE
handler on disconnect so the reset always runs in its own context. Add a test that closes a run
mid-stream (`aclose()`) and checks that no context remains.

**Status:** later

## L2: Restricted runs and the tools node rely on implicit assumptions

**Found in:** 02: Guard fails closed, tool allowlist and tool budget (code review)

**Problem:** `restricted` is not stored with a paused run, so a resumed run is never restricted. This is
safe today only because a restricted run has no tools and therefore cannot pause. Also, `run_tools` in
`backend/src/app/graphs/react.py` maps each tool reply back by `tool_call_id`. A future tool that returns a
`Command`, or a reply without that id, would raise a `KeyError`.

**Possible fix:** save `restricted` in `agent_data["pending"]` and restore it on resume. Give `run_tools`
a fallback error reply for any call that got no reply.

**Status:** later

## L3: Safeguard policy is spread over name sets and a path table

**Found in:** 02: Guard fails closed, tool allowlist and tool budget (code review)

**Problem:** the guard policy is kept as action-name sets (`GUARDED`, `RESTRICTED_OK`) in `actions.py`,
next to `PIPELINES` and `DRAFT_STAGES`. The Workspace text caps are a path table (`WORKSPACE_TEXT` in
`domain/limits.py`) walked by string paths, so renaming a field silently skips its check. Some tests also
assert on what the fake model received (`model.bound`, `model.turns`), not only on API responses.

**Possible fix:** put the guard policy on the `Stage` or pipeline definition. Move the caps to
`Field(max_length=…)` on the Workspace models once loading old, longer data is handled, for example
by validating on PATCH only. Keep the fake-model assertions only where no API output shows the same
fact.

**Status:** later

## L4: Fallback model gaps (streamed errors, silent paths, retries first)

**Found in:** 03: Model checks at startup, fallback model, health endpoint (code review)

**Problem:** the fallback only fires when the chosen model fails before its first byte. A provider
error that arrives mid-stream in a chat (HTTP 200, then an SSE error) is an `openai.APIError` that is
not an `APIStatusError`, so it does not fall back, and tokens already shown stay in front of the
error. `/call-brief` and the eligibility rule extraction (`call_rules.resolve_target`) do fall back,
but their responses do not name the model (both are extracted once and cached). `ChatOpenAI`'s
`max_retries=2` retries 502/503 with backoff before the fallback is tried, which adds latency. In a
chat the notice arrives after the fallback's streamed tokens. The embedding model and its price are not
checked at startup (OpenRouter's chat model list does not include embeddings).

**Possible fix:** treat a mid-stream provider error as a model failure and restart the turn on the
fallback (clearing the streamed tokens in the UI). Add `model_notice` to the call-brief and eligibility
responses. Lower `max_retries` to 0 for statuses the fallback covers. Emit the notice from
`with_fallback` through the stream writer when inside a graph. Check the embedding model against
OpenRouter's embeddings list.

**Status:** fixed in ticket 03 (follow-up, 2026-12-02)

## L5: Model check runs once and blocks startup up to 20 s

**Found in:** 03: Model checks at startup, fallback model, health endpoint (code review)

**Problem:** the model check runs only in the startup lifespan. When OpenRouter is unreachable the
report stays "unchecked" until a restart, and the 20 s timeout can hold up startup. `llm.reachable`
in health reflects the last check of a list cached for a day, not live provider status.

**Possible fix:** run the check as a background task at startup and re-run it when the report is
"unchecked" and older than a few minutes (e.g. on a health request).

**Status:** fixed in ticket 03 (follow-up, 2026-12-02)

## L6: Search and Eligibility show an error twice (inline and toast)

**Found in:** 05: Visible errors and retry (standards review)

**Problem:** the Search and Eligibility pages keep the mockup's inline error text (`notice`, `targetMeta`)
and now also show the toast, which adds the Retry. The same message appears twice.

**Possible fix:** keep only the toast, or show the inline text without the message. Check against the
mockup texts first (they must stay word for word).

**Status:** later

## L7: Reloading the whole Workspace after a work plan hides unsaved edits

**Found in:** 05: Visible errors and retry (review)

**Problem:** after the "Draft work plan" Action, `refreshAll` in `planning/page.tsx` replaces the local
Workspace with the server's copy. Workspace edits still pending (for example during a backend outage) stay
queued and are saved later, but the screen shows the older server values until then. This was already the
behaviour before 05.

**Possible fix:** lay the pending Workspace edits over the reloaded copy (the provider knows them).

**Status:** later

## L8: Playwright journeys can fail for reasons outside the code

**Found in:** 05: Visible errors and retry

**Problem:** two kinds of failure that are not bugs in the change under test. (1) Under parallel load, e2e/v14
failed once: the call switch never reached the backend log while live LLM journeys ran at the same time; it
passes alone and in later full runs. (2) The live journeys call the real model; v02 "impact and work plan"
failed once because the model returned an Impact plan with no outcomes (`LLMOutputError`, shown correctly).
Every ticket that runs Playwright (06, 11, 12, 14, …) can hit these.

**Seen again in 06:** v14 failed in 2 of 3 full runs, each time while the live journeys ran. It passed 27/27
when repeated alongside every non-live journey in parallel. So the trigger is the single backend process
being busy with live LLM calls; v14's 5 s wait for "other call is saved" is too short then.

**Possible fix:** run the live journeys in their own project with one worker (or tag them and run them
separately), and give the deterministic journeys recorded backend answers. Retry a live journey once
before calling it failed.

**Status:** later

## L9: In private browser mode a reload loses unsaved edits without a warning

**Found in:** 05: Visible errors and retry

**Problem:** unsaved edits are kept in memory and copied to localStorage so they survive a reload. When the
browser refuses storage (private mode, blocked site data), `writeStorage` in `frontend/src/lib/workspace.tsx`
returns false and the copy is skipped. A reload during an outage then loses the edits, and the user was told
they are "kept in this browser".

**Possible fix:** when the copy fails, say so in the toast ("Unsaved edits are lost if you reload this
page"), and warn before unload while edits are pending.

**Status:** later

## L10: Loading the call (save, eligibility, targets) is written three times

**Found in:** 06: Split the planning page (standards review)

**Problem:** "save the target, then load `/eligibility?model=` and `/targets`" appears in
`frontend/src/app/eligibility/page.tsx`, `frontend/src/components/DraftPage.tsx` and
`frontend/src/components/planning/usePlanningData.ts`. The call option type `{ id: string; label: string }[]`
is written out four times. A change to how a call loads must be made in three places.

**Possible fix:** one `loadCall(ws, model)` helper and a `CallOption` type in `frontend/src/lib/api.ts`.

**Status:** later

## L11: Search page and the saved-model check still report errors by hand

**Found in:** 06: Split the planning page (spec review)

**Problem:** C7 moved the 8 listed places onto `useReportedLoad`/`useReportedStep`. The Search page (its own
request counter and inline error, see L6) and the saved-model check in `frontend/src/lib/workspace.tsx` still
call `report`/`dismiss` by hand. They use the typed error keys, so nothing is loose, but the shape is repeated.

**Possible fix:** move them onto the shared hooks when L6 is solved.

**Status:** later

## L12: The planning context is one wide object every tab reads

**Found in:** 06: Split the planning page (standards review)

**Problem:** `usePlanningState` in `frontend/src/components/planning/PlanningContext.tsx` returns about 30
values that change for different reasons: tab state, the "add a funded project" form, the "always fed" line,
save presets, plus pass-through values from `useWorkspace`. Tickets 11, 12 and 14 will add more, and each
change re-renders every tab.

**Possible fix:** keep only shared values in the context (Workspace, agent, call, Planner, chats); move
tab-only state (the project form, `saveIdeaInputs`) into the tab that uses it; let tabs call `useWorkspace()`
themselves.

**Status:** later

## L13: The shared frontend hooks are tested only through Playwright

**Found in:** 06: Split the planning page (standards review)

**Problem:** `useReportedLoad`, `useReportedStep` and `useLatest` (`frontend/src/lib/useReportedLoad.ts`) now
carry the error handling of 8+ components: debounce, polling, Retry, overtaken loads, unmount. The frontend
has no unit test runner, so only the Playwright journeys (v23 and others) cover them. "Work test-first" names
pytest; adding a frontend test runner is a scope decision.

**Possible fix:** add Vitest with React Testing Library and test the hook's cases with fake timers.

**Status:** later
