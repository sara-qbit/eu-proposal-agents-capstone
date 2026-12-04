# Files

- [Agent Runtime and Graph Execution](agent-runtime.md) - Explains how user-selected Actions dispatch to compiled LangGraph stages, construct request-scoped context, stream typed events, and persist stage outputs. Covers tool and structured-output safeguards, human pauses and resume, previews, model fallback, and runtime resource lifecycle.
- [System Boundaries and Request Ownership](system-boundaries.md) - Maps ownership and request flow across the Next.js browser, authenticated FastAPI routes, domain services, PostgreSQL, LangGraph, and external providers. Explains Workspace role enforcement, persistence and streaming boundaries, error handling, and operational readiness.
