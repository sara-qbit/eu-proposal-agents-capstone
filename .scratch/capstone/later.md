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
