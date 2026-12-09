# 25: Docker Compose

**Spec:** `.scratch/capstone/spec.md`

**What to build:** One command starts backend, frontend and PostgreSQL + pgvector, with health checks; configuration from an env file; no secrets in images.

**Blocked by:** 03: Model checks at startup, fallback model, health endpoint, 07: Accounts and sign-in

**Status:** done

- [x] From a clean clone: copy the env example, run one command, register with the invite code, run a Search
- [x] Health checks pass; images contain no secrets

## Carried over (see `.scratch/capstone/carry-over.md`; moved from 22 by the user's scope choice)

- [x] C14: Vitest unit tests for the shared frontend hooks (`useReportedLoad`, `useReportedStep` incl. `OVERTAKEN`, `useLatest`)
- [x] C22: live Playwright journeys run apart with one worker; deterministic journeys get recorded answers (and the flaky backend test from C68)
- [x] C37: Four Page draft journey checks the AI label
- [x] C39: Playwright checks the leave warning dialog
- [x] C45: e2e/v27 keeps an unsaved Impact table edit through a work plan
- [x] C69: a real client disconnect mid-run leaves no "agent context was not reset" warning

**Status (2026-12-09):** files written and checked without Docker (not installed on this PC, the user's choice: write now, verify after the install).
- Added: `compose.yaml` (db pgvector/pg17 with `pg_isready`, backend with `/api/health`, frontend with its home page, one-off `cordis-import --if-empty` for C63), `backend/Dockerfile`, `frontend/Dockerfile` (Next standalone, `BACKEND_URL` build argument), `.dockerignore` files that keep `.env*`, `private/` and the local database out; README "With Docker Compose".
- Checked: the standalone frontend server proxies `/api` and passed Playwright 41/41 (31 deterministic, then 10 @live with one worker); both health-check commands return 200.
- Open (then): the two checkboxes above waited for Docker Desktop (C76, owner 25).
- Later the same day (the user): the database password is required from `.env` next to `compose.yaml` (`.env.example`); C77 accepted as a known limit (README). WSL2 + Docker Desktop installed; the run waits for the PC restart.
- Carry-over: C14, C22 (+ both flaky backend tests, one a real checkpoint race fixed in `_run_action`), C37, C39, C45, C63, C69 solved; new C76 (owner 25), C77 (owner 27).
- Gates: ruff check and format clean; pytest 485 passed (coverage 94%); frontend tsc, eslint, Vitest 11 passed; Playwright 41/41.

**Status (2026-12-09, Docker run, C76):** done. Docker Desktop (engine 29.10.1, Compose v5.8.1).
- Fix: the pinned `ghcr.io/astral-sh/uv:0.12.18-python3.12-bookworm-slim` tag does not exist (uv publishes pinned versions only as the bare binary image or on trixie), so the build stage is `python:3.12-slim-bookworm` with `COPY --from=ghcr.io/astral-sh/uv:0.12.18 /uv /uvx /bin/` (the same OS as the run stage).
- `docker compose up --build -d`: all three images built; db, backend and frontend healthy (`docker compose ps`); the frontend page and its `/api/health` proxy return 200 (the backend port stays unpublished); `cordis-import` imported 330,445 CORDIS participants and exited 0.
- No secrets: no `.env*` or `private/` file in either image (only Debian's empty `/etc/ssl/private`); no key, secret, password or token in `docker history`.
- The user registered in the browser and ran a Search (three `POST .../search` 200 in the backend log).
- Run from the working tree (committed state + the Dockerfile fix, the existing `.env` files), not a fresh clone; the `.env` has no `INVITE_CODE`, so registration needed none (`/api/auth/config`: `invite_required: false`). The invite path is ticket 26's demo.
