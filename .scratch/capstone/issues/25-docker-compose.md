# 25: Docker Compose

**Spec:** `.scratch/capstone/spec.md`

**What to build:** One command starts backend, frontend and PostgreSQL + pgvector, with health checks; configuration from an env file; no secrets in images.

**Blocked by:** 03: Model checks at startup, fallback model, health endpoint, 07: Accounts and sign-in

**Status:** ready-for-agent

- [ ] From a clean clone: copy the env example, run one command, register with the invite code, run a Search
- [ ] Health checks pass; images contain no secrets
