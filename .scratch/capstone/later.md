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
