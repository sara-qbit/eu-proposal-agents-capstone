# Files

- [LangGraph Agent Runtime and Action Contracts](agent-runtime.md) - Explains how workspace Actions dispatch to LangGraph stages or template preview, build run context, stream typed events, pause and resume through PostgreSQL checkpoints, and persist results and usage. Distinguishes frontend event handling and failure boundaries.
- [System Boundaries and Request Architecture](system-boundaries.md) - Maps ownership and request flow across the browser, FastAPI, domain services, PostgreSQL, LangGraph runtime, and external providers. Explains JSON and SSE paths, persistence and error boundaries, and why the health endpoint is not a readiness check.
