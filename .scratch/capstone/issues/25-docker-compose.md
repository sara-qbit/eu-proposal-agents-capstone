# 25: Docker Compose

**Spec:** `.scratch/capstone/spec.md`

**What to build:** One command starts backend, frontend and PostgreSQL + pgvector, with health checks; configuration from an env file; no secrets in images.

**Blocked by:** 03: Model checks at startup, fallback model, health endpoint, 07: Accounts and sign-in

**Status:** ready-for-agent

- [ ] From a clean clone: copy the env example, run one command, register with the invite code, run a Search
- [ ] Health checks pass; images contain no secrets

## Carried over (see `.scratch/capstone/carry-over.md`; moved from 22 by the user's scope choice)

- [ ] C14: Vitest unit tests for the shared frontend hooks (`useReportedLoad`, `useReportedStep` incl. `OVERTAKEN`, `useLatest`)
- [ ] C22: live Playwright journeys run apart with one worker; deterministic journeys get recorded answers (and the flaky backend test from C68)
- [ ] C37: Four Page draft journey checks the AI label
- [ ] C39: Playwright checks the leave warning dialog
- [ ] C45: e2e/v27 keeps an unsaved Impact table edit through a work plan
- [ ] C69: a real client disconnect mid-run leaves no "agent context was not reset" warning
