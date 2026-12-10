---
type: system architecture
title: System Boundaries
description: Maps ownership and request flow across the Next.js browser, authenticated FastAPI routes, domain services, PostgreSQL, LangGraph, and external providers. Explains Workspace authorization, account-owned startup data, persistence, streaming, and operational boundaries.
tags: [architecture, backend, api, frontend, authentication, workspace, persistence]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-965cc6f8f01a0788709d401a
    resource: repo://backend/src/app/agents/call_rules.py
  - id: openwiki-source-5ef4118e23e264a838849d5d
    resource: repo://backend/src/app/agents/eligibility.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-63a0772d331a29946f3e8799
    resource: repo://backend/src/app/api/auth.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-0ca965c1b29ace25d0838450
    resource: repo://backend/src/app/api/members.py
  - id: openwiki-source-6187e224b3e09993b9803cf3
    resource: repo://backend/src/app/api/privacy.py
  - id: openwiki-source-9dc8e454a2e1d4790ef79daf
    resource: repo://backend/src/app/api/share_links.py
  - id: openwiki-source-dd1589e29b5baccc38a895e2
    resource: repo://backend/src/app/api/startups.py
  - id: openwiki-source-8188e61ce9e428cb78ccd979
    resource: repo://backend/src/app/clients/funding_tenders.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-f76f4860192f0e43637b05be
    resource: repo://backend/src/app/db/accounts.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-95cb9d0fcb47ad2fb115e78a
    resource: repo://backend/src/app/db/startups.py
  - id: openwiki-source-0e62744e20fc61e146d04b07
    resource: repo://backend/src/app/domain/accounts.py
  - id: openwiki-source-b63d4596c5797ad2b716f3cf
    resource: repo://backend/src/app/domain/startup_follow_up.py
  - id: openwiki-source-1c52d61998c9b54a7735287a
    resource: repo://backend/src/app/domain/workspace.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-320ce4c1a5c72181a4bd01ca
    resource: repo://backend/src/app/model_checks.py
  - id: openwiki-source-fd69a96645200aeecfab0422
    resource: repo://backend/src/app/tracing.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-ec5e75678097029d369dbfd0
    resource: repo://backend/tests/test_privacy.py
  - id: openwiki-source-dd7a135a26071a6fb3344e22
    resource: repo://backend/tests/test_roles.py
  - id: openwiki-source-b1262f0a8fcf9c43104410df
    resource: repo://backend/tests/test_share_tokens.py
  - id: openwiki-source-6e2f640ee5b06de9f1eb4013
    resource: repo://backend/tests/test_startups.py
  - id: openwiki-source-932b292ebb1a78b38a2e9f16
    resource: repo://frontend/e2e/v11.spec.ts
  - id: openwiki-source-a67a61b15a799417aa411956
    resource: repo://frontend/next.config.ts
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-d9317300f3abccda298f8edd
    resource: repo://frontend/src/app/join/page.tsx
  - id: openwiki-source-22cc25acc12440a3cdc3b4a6
    resource: repo://frontend/src/app/planning/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
  - id: openwiki-source-c79d84f879e559cd7b812ec5
    resource: repo://frontend/src/components/DraftPage.tsx
  - id: openwiki-source-ce9f97b07d28c86b985a71d2
    resource: repo://frontend/src/lib/actions.ts
  - id: openwiki-source-4735c40fd9ffe1e0754310f9
    resource: repo://frontend/src/lib/api.ts
  - id: openwiki-source-e9ff539c396bb7e834439c24
    resource: repo://frontend/src/lib/auth.tsx
  - id: openwiki-source-bf04404809e776f90d2d89b5
    resource: repo://frontend/src/lib/workspace.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# System Boundaries

## Ownership and trust boundaries

The Next.js application owns presentation, browser-local preferences, and an optimistic Workspace view. Its same-origin `/api/*` requests are proxied by Next.js to FastAPI; the browser does not learn `BACKEND_URL`. FastAPI owns authentication and authorization, validates and orchestrates requests, invokes domain operations, and coordinates persistence and external integrations. Domain modules own operation-specific decisions: Search retrieves and ranks calls, Eligibility evaluates rules, Planner computes planning output, and named agent Actions run fixed LangGraph stage pipelines. PostgreSQL is the durable application store. A separate pool and LangGraph PostgreSQL objects own graph checkpoints and long-term memory. No supervisor graph chooses arbitrary operations: the UI-selected route or Action determines the work.

A Workspace ID is an identifier, not a credential. Workspace routes require a valid signed-in session and membership. Roles are `viewer`, `editor`, and `owner`: viewers can read, editors can also write and run Actions, and owners can manage members, share links, privacy settings, and deletion. The server enforces the minimum role on each route; hiding controls in the browser is only a usability measure. A share link is a time-limited invitation to join a single Workspace with viewer or editor role, not an anonymous read URL. After joining, the user accesses Workspace data through their own session and membership.

Startup Profiles form a separate, account-scoped boundary: profile, match, outreach, and follow-up data are selected by the authenticated user ID, not a Workspace ID. The public country/options endpoints are informational; profile reads and writes, matching, outreach, shortlisting, and opening a Workspace require sign-in. A newly opened Workspace created from a startup match is separately owned by that user and then follows normal Workspace membership rules.

```mermaid
sequenceDiagram
    participant Browser as Next.js browser
    participant Proxy as Next.js API proxy
    participant API as FastAPI routes and role dependencies
    participant Domain as Domain services or Action runner
    participant DB as Application PostgreSQL
    participant Graph as LangGraph PostgreSQL runtime
    participant External as Portal and model providers
    Browser->>Proxy: Same-origin JSON or Action request with session cookie
    Proxy->>API: Forward /api request
    API->>DB: Resolve session, membership, role, or account-owned records
    alt JSON operation
        API->>Domain: Search, eligibility, Planner, startup, or other service
        Domain->>External: Optional provider request
        Domain-->>API: Domain result
        API->>DB: Save applicable Workspace or account data and usage
        API-->>Proxy: JSON result or typed error response
    else SSE Action or resume
        API->>Domain: Run named Action pipeline
        Domain->>Graph: Checkpoint or resume thread state
        Domain->>External: Model or optional data-source call
        Domain->>DB: Persist stage results, pending metadata, and usage
        Domain-->>Proxy: SSE event stream
    end
    Proxy-->>Browser: JSON response or forwarded stream
```
*The diagram shows the same-origin and authenticated API boundaries, and distinguishes ordinary JSON operations from checkpointed Action streams.*

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : joins
    WORKSPACE ||--o{ MEMBERSHIP : grants
    USER ||--o| STARTUP_PROFILE : owns
    WORKSPACE {
        string id
        jsonb data
    }
    STARTUP_PROFILE {
        string user_id
        jsonb data
        jsonb matches
        jsonb outreach
        jsonb shortlist
    }
    USER {
        string id
        string email
    }
    MEMBERSHIP {
        string workspace_id
        string user_id
        string role
    }
```
*Workspace JSON and membership are Workspace-scoped; startup profile and follow-up JSON are keyed directly to one user account.*

## Authentication, membership, and invitations

`AuthProvider` checks `/api/auth/me` to establish browser sign-in state. Registration and sign-in create an `eu_session` cookie marked `httpOnly` and `SameSite=Lax`, with `Secure` controlled by `cookie_secure`; browser JavaScript cannot read the token. The database stores a SHA-256 digest of a random session token, not the bearer token. Sessions expire after 14 days. Passwords are Argon2id hashes; sign-in checks a stand-in hash for unknown emails to avoid making unknown accounts a fast timing distinction. If auth checking returns 401, the frontend shows the signed-out state; an unavailable API is reported separately.

Every Workspace route depends on `CurrentUser` and a role-specific dependency. The dependency first looks up membership and checks the minimum role, then loads the Workspace. Missing membership and a nonexistent Workspace both return 403, so the ID alone does not distinguish another person's Workspace from a missing one. Viewer dependencies protect reads; editor dependencies protect mutations and Action execution; member/share-link management is owner-only except that any member may leave. Membership updates lock the Workspace's membership rows, and a Workspace cannot be left without an owner.

Owners can add an existing account by email, change roles, remove members, and create or revoke share links. Link roles are only viewer or editor; allowed expiry is 1, 7, or 30 days. The random token is displayed once and only its digest is stored. A signed-in recipient submits it to `/api/share-links/join`; unknown, revoked, and expired links share the same refusal. The token is carried in the fragment of `/join#<token>`, removed from the address bar as soon as read, and is not sent in the initial HTTP request. Joining adds membership in only the link's Workspace and never lowers an existing role. See [Workspace and Persistence](../concepts/workspace-and-persistence.md) for the shared data model.

## Browser state and request adapters

After sign-in, `WorkspaceProvider` loads the user's most recently opened Workspace from `/api/workspaces`; when the account has none, it creates the first one. It does not choose a Workspace from a `?ws=` query parameter; legacy `ws` query values are removed. The model choice is stored separately as `eu-agents.model`, not persisted in the Workspace, and is sent as a model identifier when relevant. Provider secrets remain on the backend.

Workspace edits update local UI state immediately. Ordinary Workspace patches are debounced for 500 ms; target changes are flushed immediately. Failed saves remain in a per-Workspace browser backup and can be retried; invalid fields are set aside so a refused edit does not indefinitely block other changes. Agent-result edits have their own PATCH path. `saveNow` sends the relevant fields before Search and Eligibility read server state, but this is a separate request, not a transaction with the subsequent operation. On sign-out, app-local storage is cleared. Viewers are read-only in the UI and do not queue edits; route authorization remains authoritative if a role changes while a page is open.

`frontend/src/lib/api.ts` sends JSON through same-origin fetch and raises `ApiError` for network failures and non-2xx responses. It dispatches signed-out and forbidden browser events for corresponding API errors. The separate `frontend/src/lib/actions.ts` adapter posts JSON, parses SSE `data:` frames, and reports initial transport/non-OK, stream-read, or parse failures to the event callback as `error` events. These distinct adapters explain why JSON callers catch exceptions while Action UIs consume typed stream events.

## Backend lifecycle, persistence, and health

Run the API with `uv run python -m app` from `backend/`; it binds Uvicorn to `127.0.0.1:8000` and selects a selector event loop on Windows for psycopg. FastAPI lifespan configures optional LangSmith tracing, initializes the application database, initializes the separate LangGraph runtime against the same resolved database URL, and starts model checks as a background task that does not delay startup. Shutdown cancels the checker and closes both runtime and application pools. The application pool has a maximum of eight connections; the graph pool has a maximum of six. LangGraph initialization sets up the PostgreSQL checkpointer and Store; runtime accessors fail if they have not been initialized.

The application PostgreSQL schema stores Workspace JSONB, users, session digests, memberships, share-token digests, account-owned startup profiles and their saved matches/outreach/shortlists, API cache entries, calls and vector embeddings, call rules, document chunks and vectors, and usage records. `DATABASE_URL` selects the database; when it is empty, the database module starts an embedded `pgserver` in the configured data directory. Repositories own SQL access and Pydantic Workspace reconstruction. Workspace saves merge only fields and `agent_data` keys changed since the copy was loaded, under a row lock, so concurrent updates to different fields are not blindly overwritten. LangGraph checkpoint and memory operations use the separate runtime pool rather than the application repository pool.

`/api/health` probes the application database with `SELECT 1` and returns 503 if that probe fails. It reports whether LLM access is configured and the most recent background OpenRouter model-check report; reachability is unknown until a check runs. The model check verifies configured model IDs and prices against provider model lists, runs at startup in the background and repeats daily when successful or every few minutes while unchecked. `/api/models` is a model-menu/configuration endpoint, not a live provider probe. CORS origins are backend-configured; they are browser cross-origin policy and do not authenticate users. Settings also control database location, secure cookies, invite requirement, model fallbacks, Portal/OpenAlex settings, LangSmith tracing, and Action rate limits. See [Configuration and Runtime](../operations/configuration-and-runtime.md).

## JSON operations and domain ownership

API route handlers own HTTP concerns: authentication dependencies, input checks, loading Workspace or account state, calling a service, shaping the response, and persisting applicable state or usage. They do not implement a general-purpose LLM router. Workspace PATCH merges known top-level fields into a validated Pydantic Workspace; `id` and `agent_data` are ignored, unknown fields are rejected, and the validated changes are saved. When a target changes, the API shelves call-scoped results, answers, and work packages for the old call and restores saved state for the new call; accompanying `key_answers` are discarded to prevent old-call answers carrying across. Changes to project inputs also trigger project-list reindexing.

Representative synchronous operations show the boundary:

- Search calls the fixed `run_search` pipeline. The pipeline fetches Portal calls, filters and ranks them, adds eligibility badges, and returns up to 20 cards with optional explanations. Portal failure selects example calls; unavailable embedding/model access allows keyword ranking, and explanation failure does not discard results. The route stores compact recent result identifiers in Workspace `agent_data` and records nonzero usage.
- Eligibility resolves general/example rules directly or resolves call-specific rules before applying deterministic `evaluate` logic to Workspace partners. Live-call conditions can be extracted once and cached; failed/unavailable extraction falls back to general rules marked unchecked, and uncertain extracted conditions are warnings. Search badges use cached/example/general rules rather than triggering extraction. The route records usage when resolution incurred it.
- Planner is deterministic. Other Workspace JSON routes expose target options, usage, call briefs, project lists, chat history, agent data, and memories. Generation/resume is not a JSON chat route: those Actions use SSE.
- Startup routes serve the authenticated user's saved `StartupProfile`, derive its at-a-glance rules, and run Find matches and outreach through domain/agent services. Latest matches and outreach replace the previously saved results; shortlist edits lock the profile row so concurrent changes do not overwrite one another. Follow-up tracks visits and calls first seen. Opening a Workspace accepts only a matching or shortlisted, still-open call, then creates a separate Workspace with the user as owner.

The Funding & Tenders Portal client, OpenRouter model/embedding client, OpenAlex/arXiv tools, and RAG integrations are called by backend services and tools, never by the browser with provider keys. OpenRouter availability means a key is configured, not that a live call will succeed. Model identifiers are checked against the configured menu; model-call fallback and operation-specific fallbacks are distinct from guaranteed provider health. More on the operation pipelines: [Call Search and Eligibility](../workflows/call-search-and-eligibility.md) and [Startup Matching and Follow-up](../workflows/startup-matching-and-follow-up.md).

## SSE Actions, persistence, and resume

`POST /api/workspaces/{workspace_id}/actions/{action}` and `/runs/{thread_id}/resume` are editor-only EventSource responses. The route adapts runner events to SSE frames. `agents/actions.py` maps an explicit action name to a fixed pipeline; graphs are compiled lazily after the runtime is ready and cached. Stages construct context from the current Workspace and relevant call/memory/project data. When a stage finishes, its owned result and usage are saved before a later stage builds fresh context. Events include progress, tokens, messages, interruptions, results, preview notices, and errors. A per-Workspace rate limit and input/message guards run before eligible model work.

A graph interrupt records pending action, stage, model, parameters, and target in Workspace `agent_data`; LangGraph checkpoint state is keyed by thread ID. Resume requires both that pending metadata and the matching graph checkpoint, and refuses if the selected target differs. Missing pending metadata is a user-input failure. If no OpenRouter key is configured, the runner uses a template preview path, saves applicable results, and reports zero usage rather than running model-backed stages. Preview drafts do not receive an Evaluator score. See [Agent Runtime](agent-runtime.md) and [Agent Actions and Proposal Drafting](../workflows/agent-actions-and-proposal-drafting.md).

```mermaid
stateDiagram-v2
    [*] --> Running: Editor starts named Action
    [*] --> Preview: Action without OpenRouter key
    Running --> Running: Save finished stage before next stage
    Running --> Paused: Graph emits interrupt
    Paused --> Running: Resume with pending metadata and checkpoint
    Running --> Completed: Result event
    Running --> Failed: Error event
    Paused --> Failed: Pending run missing or target changed
    Preview --> Completed: Template result saved
    Completed --> [*]
    Failed --> [*]
```
*Model-backed Actions may pause and resume from checkpoint state; no-key Actions complete by saving applicable template output.*

## Privacy, deletion, errors, and validation

LangSmith tracing is disabled by default and can be enabled only by the Workspace owner. When enabled and configured on the server, traces are redacted before submission; they preserve operational details such as model/token usage and tool names while replacing proposal, partner, budget, and other user content. Startup Profile matching and outreach are not traced. Workspace deletion first deletes its LangGraph Store items and checkpoint threads, then deletes application Workspace rows and its Workspace-scoped documents and usage; membership and share-link rows cascade with the Workspace. The ordering avoids leaving unreachable memories or runs if application-row deletion fails. Startup profiles are user-owned and are not part of this Workspace deletion operation.

`AppError` subclasses carry a user-safe message, code, and status. The FastAPI handler serializes them as `{error, message, field?}` using the exception status; input errors are 422 and may identify a field, authentication failures are 401, authorization failures are 403, and provider/model-output failures are generally 502. Unexpected exceptions are not transformed by this `AppError` handler and remain server errors. The SSE wrapper is a separate boundary: typed application exceptions become safe `error` events, while unexpected exceptions are logged and emitted as a generic `app_error` event without leaking a traceback. The JSON and SSE frontend adapters preserve their corresponding error styles.

## Feature boundaries and representative tests

Search and Eligibility pages use synchronous JSON APIs; Planning combines deterministic Planner output with SEA/PM Actions; Pager and Four Page drafting use streamed Actions and human review. Backend tests clear provider keys and mock/offline service behavior against an isolated temporary embedded PostgreSQL database. The `clean_db` fixture truncates application tables between tests. API tests cover Workspace creation/patching and input errors; focused Search/Eligibility, Action preview, graph, role, share-token, privacy/deletion, and Startup Profile tests cover their respective boundaries. The current `frontend/e2e/v11.spec.ts` checks that Planning impact chat is available; it is not end-to-end provider coverage or a Workspace access-control test.

Use [Workspace and Persistence](../concepts/workspace-and-persistence.md) for the domain state lifecycle, and consult tests such as `backend/tests/test_api.py`, `backend/tests/test_roles.py`, `backend/tests/test_share_tokens.py`, `backend/tests/test_privacy.py`, `backend/tests/test_startups.py`, and `backend/tests/test_preview.py` when changing API, authorization, invitation, deletion, account-owned startup data, or preview boundaries.
