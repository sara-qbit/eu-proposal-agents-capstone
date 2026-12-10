---
type: concept
title: Workspace and Persistence
description: Explains Workspace state ownership, membership-scoped access, JSONB save and merge behavior, call isolation, and the separate LangGraph, RAG, usage, cache, and account-owned startup persistence surfaces.
tags: [workspace, persistence, state-management, authorization, database, rag, agent-memory]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-326a0d51821ac417d2ab404c
    resource: repo://backend/src/app/agents/drafting.py
  - id: openwiki-source-1d61648ae502f9882a3a47e4
    resource: repo://backend/src/app/agents/project_list.py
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
  - id: openwiki-source-5827e049e3f368e3b3628b88
    resource: repo://backend/src/app/clients/http_cache.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-95cb9d0fcb47ad2fb115e78a
    resource: repo://backend/src/app/db/startups.py
  - id: openwiki-source-b63d4596c5797ad2b716f3cf
    resource: repo://backend/src/app/domain/startup_follow_up.py
  - id: openwiki-source-1c52d61998c9b54a7735287a
    resource: repo://backend/src/app/domain/workspace.py
  - id: openwiki-source-fbbc81006e81fba0b3ef83ba
    resource: repo://backend/src/app/graphs/react.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-539ff1e55b1e385204a4bb93
    resource: repo://backend/tests/conftest.py
  - id: openwiki-source-323bd9c220330420b4d326c8
    resource: repo://backend/tests/test_accounts.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-a94c890f49af6c006888b518
    resource: repo://backend/tests/test_call_scope.py
  - id: openwiki-source-5149d8c92ee2f36accaea89b
    resource: repo://backend/tests/test_draft_work_plan.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-ec5e75678097029d369dbfd0
    resource: repo://backend/tests/test_privacy.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-3ac17dafb75eec50d34cea93
    resource: repo://backend/tests/test_v15_backend.py
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-d9317300f3abccda298f8edd
    resource: repo://frontend/src/app/join/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
  - id: openwiki-source-bf04404809e776f90d2d89b5
    resource: repo://frontend/src/lib/workspace.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Workspace and Persistence

A **Workspace** is the persisted project context consumed by search, eligibility, planning, and proposal agents. Editable project inputs and most agent-produced data share a PostgreSQL JSONB document, but access is controlled by signed-in account membership—not by knowing its id. Browser edits, server-side field merging, call switching, graph checkpoints, Store records, usage, caches, and RAG documents each have different boundaries and failure behavior.

See [System Boundaries](../architecture/system-boundaries.md) for component ownership and [Agent Actions and Proposal Drafting](../workflows/agent-actions-and-proposal-drafting.md) for how Actions use and persist Workspace inputs.

## Workspace model and authority

`app.domain.workspace.Workspace` is the backend Pydantic schema at the API and persistence boundary. It contains identity and name, selected `target`, consortium `partners`, `search` criteria, proposal context (`projects`, `pubs`, TRLs and `key_answers`), work packages and costs, progress flags, and flexible `agent_data`. Defaults produce a starter project with three partners, a `gen-RIA` target, and four work packages; budget fields start empty. `extra="ignore"` applies when Pydantic validates a model; the Workspace PATCH handler separately rejects unknown root keys. The frontend type is a client-side mirror, not the authority for accepted fields or persistence.

Workspace ids are 12-character hexadecimal strings. The repository stores the complete model JSON in `workspaces.data` (JSONB), keyed by id; writes refresh `updated_at`. `get_workspace` remembers the JSON loaded into a model copy. On save, the repository locks the row, compares this copy with its remembered base, and merges only changed top-level Workspace fields and changed `agent_data` keys into the latest stored JSON. This prevents concurrent changes to different root fields or agent-data keys from overwriting each other. It is not a general recursive merge: concurrent edits within one top-level value such as `partners` are conflicts at that root key, and concurrent edits to the same agent-data key can replace one another. The special `agent_data.pending` map is merged per run, so concurrent Action pauses/completions for distinct runs preserve each other's entries. A Workspace never loaded from storage has no comparison base and is written whole. A loaded copy whose row was deleted is refused rather than reinserted, preventing a racing save from resurrecting a deleted Workspace. The role tests exercise overlapping distinct-field saves and a simultaneous Workspace/agent-data edit; privacy tests cover deletion racing with a save.

The ordinary Workspace PATCH overlays submitted root fields, validates the rebuilt model, and saves it. Nested structures are replaced as a root value, not recursively patched. `id` and `agent_data` are ignored through this route; unknown root fields and invalid values are rejected. A target change first shelves/restores call-specific data; a simultaneous `key_answers` patch is discarded so it cannot be applied to the newly selected call. Patches affecting `projects`, `pubs`, or `target` also reindex Workspace-local knowledge. Agent code saves `agent_data` through the repository. The separate `/agent-data` endpoint validates edits against its allowlist before saving.

## Accounts, membership, and Workspace access

Workspace routes require a valid `eu_session` cookie. Registration and sign-in create random session tokens, while the database stores only their digest; passwords are stored as Argon2id hashes. The cookie is httpOnly and SameSite=Lax, with secure behavior controlled by `cookie_secure`. A session lasts 14 days. A Workspace id is only a lookup identifier, never a credential: every Workspace route uses a membership dependency, and unknown Workspaces and non-member Workspaces both return 403 to avoid revealing whether an id exists.

Membership roles are ordered: **viewer** can read, **editor** can read, edit, and run Actions, and **owner** can also manage membership and share links. New Workspaces are owned by their creator. Owners add existing accounts by email and control membership roles; a member may leave, but changes are serialized against membership rows and a Workspace must retain at least one owner. An owner can create a time-limited viewer or editor share token. The raw random token is shown once and only its digest is stored. A signed-in user joins through the share-link endpoint; expired, revoked, and unknown tokens are refused. Joining never lowers an existing role, and the token is scoped to one Workspace. Share-link join is distinct from directly opening a Workspace by id.

The browser's normal startup loads the signed-in user's Workspace menu and opens the most recently opened Workspace; if there are none it creates one. The old `?ws=` route is explicitly removed from the address and is not an identity mechanism. A share link carries its token after `#` on `/join`; the join page reads and removes the fragment, joins through the authenticated endpoint, marks the Workspace opened, then returns home to load it from the user's list. Local storage holds the selected model and per-Workspace unsaved-edit backups, not authority to access a Workspace. Storage denial leaves the active tab functional but prevents those values from surviving reload.

```mermaid
sequenceDiagram
    participant Browser
    participant Join as Join page
    participant API
    participant Auth as Membership check
    participant DB as PostgreSQL
    Browser->>API: Load my Workspaces with session cookie
    API->>Auth: Resolve user and membership role
    Auth->>DB: Read session and membership
    DB-->>Auth: User and role
    Auth-->>API: Require viewer or editor
    API-->>Browser: Workspace list or Workspace data
    Browser->>Join: Open share URL fragment
    Join->>API: POST token to join endpoint
    API->>DB: Validate token and add membership
    API-->>Join: Workspace id and role
    Join->>Browser: Return home and load member Workspace
```

The diagram distinguishes authenticated membership access from the one-time link flow that establishes membership.

## Browser saves, retries, and save-before-action

`WorkspaceProvider.update` optimistically updates the displayed Workspace and queues changed root fields; normal Workspace edits debounce for 500 ms, while a target switch schedules immediately. Agent-result edits use a separate `/agent-data` saver. The saver keeps in-flight and pending edits in a local-storage backup per Workspace. On ordinary transport/server failures it keeps the failed patch, merges newer edits over it, surfaces a Retry action, and restores the backup on the next load. For a `user_input_error`, it sets refused keys aside so one rejected field cannot prevent other edits from being retried; those keys wait for a user change. This is retryable client behavior, not a guarantee that browser shutdown flushes outstanding timers or that storage is available.

`saveNow` sends its supplied patch immediately and waits for the backend response; it is a direct call rather than a drain of every debounced queue. Action entrypoints explicitly use it when they need server state to reflect current UI values: search saves `search` and `partners` before requesting results; the eligibility check saves `partners` before loading the selected target's rules and options. Choosing another eligibility target does not itself change the Workspace's saved `target`; that occurs only when the user explicitly saves the call and Workspace name. Planning and draft flows also save the relevant fields before requests. A failed explicit save prevents that caller's subsequent request. `saveAll` flushes both queues before sign-out or workspace navigation, and reports whether unsaved edits remain. A viewer is read-only in the provider and its saver paths do not send edits; the API still enforces role on every request.

```mermaid
flowchart TD
    Edit[User edit] --> Local[Update visible state]
    Local --> Queue[Queue root-field patch]
    Queue --> Backup[Keep pending and in-flight edits in browser backup]
    Queue --> Debounce[Wait 500 ms or flush target switch]
    Debounce --> Patch[PATCH Workspace]
    Patch --> Merge[Lock row and merge changed fields]
    Merge --> Save[Persist JSONB]
    Patch -->|Failure| Retry[Keep edits and expose Retry]
    Action[Search or eligibility] --> Immediate[saveNow relevant inputs]
    Immediate --> Read[Request action after save succeeds]
```

This flow shows the difference between retryable autosave and the explicit save boundary before an action.

## Switching calls inside one Workspace

Changing `target` does not create another Workspace. `switch_call` shelves call-owned agent results in `agent_data.by_call`, alongside `key_answers` and editable `wps`; choosing a previously visited target restores those values. A call without saved answers/results starts with empty call results, while shared state such as `last_search` remains. The selected call is tracked in `active_call`. Agent runs reconcile this value with `target` before use. Chat thread ids include Workspace, agent, and target, so histories are call-specific; ordinary Action stages use fresh thread ids. The Project list has a separate Store namespace containing both Workspace id and call id.

The target PATCH persists the new call state and triggers RAG reindexing. The server discards a simultaneous `key_answers` patch during a target switch. Memory facts share the Workspace memory namespace but are tagged for one call or all calls; context construction and the memory listing include the selected call's facts and all-call or legacy untagged facts.

```mermaid
flowchart LR
    Target[Select target] --> Switch[Switch call state]
    Switch --> Shelf[Shelve current results and work packages]
    Switch --> Restore[Restore selected call or start empty]
    Restore --> Persist[Save Workspace JSON]
    Persist --> Reindex[Reindex selected-call knowledge]
    Target --> Thread[Use target-specific chat thread]
```

Call switching keeps Workspace results and graph chat histories distinct while shared inputs remain shared.

## PostgreSQL ownership and shared versus scoped data

Application startup initializes the primary PostgreSQL schema and a separate LangGraph PostgreSQL runtime against the resolved database URL. `DATABASE_URL` selects the server; otherwise `pgserver` starts a local embedded PostgreSQL instance. Both pools are closed at application shutdown. The primary schema includes account/session/membership/share-token tables as well as the application tables below; LangGraph owns its checkpoint and Store tables.

| Store | Scope and contents | Persistence boundary |
| --- | --- | --- |
| `workspaces` | One complete Workspace JSONB document per id. | Editable inputs and most agent results; `updated_at` tracks saves. |
| `users`, `sessions`, `memberships`, `share_tokens` | Accounts, hashed session/share tokens, roles and invitations. | Authorize Workspace API access; not Workspace document contents. |
| `startup_profiles` | One profile per account plus saved matches, outreach, shortlist, and visit timestamps. | Startup matching/follow-up data belongs to the user, not a Workspace; profile removal follows account deletion. |
| `cordis_participants` | Imported participant funding figures used as aggregate reference data. | Shared imported dataset, not user or Workspace-owned content. |
| `calls`, `call_rules` | Shared call records and eligibility rules. | Not copied into each Workspace. Call embeddings are invalidated when matching text changes. |
| `api_cache` | External response bodies with key, source, and fetch time. | Shared cache, not keyed by Workspace; callers select freshness TTL. |
| `documents` | Chunked RAG text, metadata, full-text vector and optional embedding. | Empty `workspace_id` means global; a nonempty id scopes the row to that Workspace. |
| `usage_log` | Optional Workspace id, action, model, input/output tokens, cost and timestamp. | Accounting and rate-limit data, not Workspace state. |
| LangGraph checkpoint tables | Graph state keyed by thread id. | Persisted graph runs, including paused execution and chat history. |
| LangGraph Store | Workspace memories and per-call Project list entries. | Separate from Workspace JSON and checkpoint thread state. |

### Shared external-response cache

`cached_get` hashes the HTTP method, URL, and sorted request parameters and checks the shared PostgreSQL cache using the caller-provided TTL. Secret parameters are added to the outgoing request but excluded from the cache key. A cache hit is therefore reusable across Workspaces, and freshness policy is set by each caller rather than one global TTL. The table records a source label and JSONB body. Only this external GET helper behavior is described here; it does not imply all backend or browser requests are cached.

### Scoped RAG and project knowledge

The `documents` table stores overlapping chunks (up to 3,200 characters, with a 400-character overlap). Inserts deduplicate by a hash of source, reference, and chunk plus `workspace_id`. New rows are embedded in batches when LLM access is configured. An embedding `AppError` is logged without undoing inserted text, so full-text keyword search remains available; vector ranking is skipped when embeddings are unavailable or fail. Search combines full-text and vector rankings through reciprocal-rank fusion.

Retrieval admits global rows (`workspace_id=''`) and rows for the requesting Workspace. When a caller supplies `call_id`, call-source documents must also match that reference; an empty call id excludes call-source documents. Agent knowledge search and drafting pass the selected call. Other Workspaces' local documents are excluded by the Workspace predicate.

Call search results and externally sourced papers, CORDIS projects, and arXiv content are global by default. The consortium's own funded projects and publications are local to its Workspace. Startup Profile data and its saved match/outreach/shortlist records remain in `startup_profiles` and are not copied into the Workspace unless a user explicitly opens a matching or shortlisted call as a new Workspace; that flow seeds partner 1 from the startup profile and selects/saves the call. The Project list is stored in LangGraph Store by Workspace and call, and its RAG projection is Workspace-scoped. The Workspace PATCH handler reindexes after changes to `projects`, `pubs`, or `target`; API Project list add/delete endpoints also reindex. Reindex deletes the prior scoped `funded_project`, `publication`, and `project_list` rows, then recreates the projection from current inputs and the selected call's list. Agent tool additions write the Project list Store but do not themselves call this API reindex path, so do not assume every Store write immediately refreshes the RAG projection.

## Agent data, checkpoints, memories, and usage

`agent_data` stays in Workspace JSON because Action stages consume and update it together with project inputs. Search saves a compact `last_search` call list there; the targets endpoint offers general-rule options, recent search results, and the current target. A completed live Action stage applies its result and saves Workspace JSON before rebuilding context for a later stage. When an Action interrupts, Workspace `agent_data.pending` stores action, stage, model, parameters, and target for the API resume route; concurrent changes to this map merge per run so one run ending does not erase another paused run. LangGraph checkpoints separately hold the paused graph state. Draft-review details may also be copied into the stage result. Public agent-data responses omit `pending`; the dedicated edit endpoint accepts only validated user-editable keys. The graph state and Workspace's resume metadata are complementary records: neither substitutes for the other.

The LangGraph runtime initializes an `AsyncPostgresSaver` checkpointer and an `AsyncPostgresStore`. Compiled agent and drafting graphs use the checkpointer. Chat history reads the target-specific chat thread, while per-stage action threads are freshly generated. `AgentContext` is a temporary runtime context rebuilt from Workspace and related data at run/resume time; it is not itself the persisted Workspace or checkpoint. Long-term memory facts use the Store namespace `("workspace", workspace_id, "memories")`, tagged with a call or an empty all-calls marker. The `remember` tool writes there; context construction reads the applicable facts. Memory endpoints validate Workspace membership and list/delete these facts independently of JSONB. Store Project list entries use `("workspace", workspace_id, "projects", call_id)`.

Without configured LLM access, `run_action` uses preview templates. Preview actions save generated results into Workspace JSON before returning; a work-plan preview also updates editable work packages. Preview chat returns a template message and does not create graph chat history. Preview reports zero usage, unlike live model stages.

Usage records are also independent of Workspace JSON. Search, eligibility and live Action stages log nonzero model usage; the usage endpoint aggregates tokens, cost, action count, and cost by model for a single Workspace. The same table supports the hourly Action limit, which excludes `guard`, `search`, and `eligibility_rules` from the count.

```mermaid
erDiagram
    WORKSPACES {
        text id PK
        jsonb data
        timestamptz updated_at
    }
    MEMBERSHIPS {
        text workspace_id FK
        text user_id FK
        text role
    }
    API_CACHE {
        text key PK
        text source
        jsonb body
        timestamptz fetched_at
    }
    CALLS {
        text id PK
        jsonb data
        text content_hash
        vector embedding
    }
    DOCUMENTS {
        bigint id PK
        text content_hash
        text workspace_id
        text source
        text ref
        vector embedding
    }
    USAGE_LOG {
        bigint id PK
        text workspace_id
        text action
        text model
        double cost_usd
    }
    WORKSPACES ||--o{ MEMBERSHIPS : membership
```

This application-level view emphasizes membership ownership and Workspace-scoped documents and usage; LangGraph persistence is a separate PostgreSQL runtime.

## Account-owned Startup Profile and deletion lifecycle

The startup product has a different owner boundary from consortium Workspaces. `startup_profiles` has `user_id` as its primary key and a foreign key to `users` with `ON DELETE CASCADE`; it stores the user's `StartupProfile` JSON plus saved matches, outreach drafts, shortlist, and visit timestamps. `/api/startups/profile`, matches, outreach, and follow-up routes use the signed-in `CurrentUser` id, so callers do not choose another profile's id. The public country/options endpoints are exceptions, not profile data access. A missing profile is returned as an empty profile view; saving a profile creates or replaces only that user's row. Matching and outreach replace the saved result for that account. Opening a startup call as a consortium project is an explicit bridge: only a matching or shortlisted, non-closed call is accepted; the server creates a separate Workspace, seeds its first partner from the profile, selects/saves the call, and gives the user owner membership. The original profile and results remain separate.

Workspace deletion is owner-only (`DELETE /api/workspaces/{workspace_id}`) and is deliberately sequenced across two persistence systems. It first deletes the Workspace's LangGraph Store items under `("workspace", workspace_id, ...)` and checkpoint threads whose IDs begin with `workspace_id:`; only then does it delete Workspace-scoped RAG documents and usage rows, followed by the relational Workspace row. Database foreign keys cascade memberships and share tokens. This order is retryable if LangGraph cleanup raises before the relational delete: the Workspace remains listed and an owner can retry. The deletion API test seeds and verifies removal of each of these data classes and confirms an editor cannot delete.

An Action may still be running as deletion happens. A loaded Workspace save refuses to recreate a missing row; the Action stream's final cleanup then removes any memories, checkpoints, usage, or Workspace-owned records the run wrote after the initial delete. The browser removes that Workspace's local unsaved-edit backup after successful deletion and navigates away; account sign-out clears the app's local storage. Deleting a Workspace does not delete its members' accounts or their account-owned Startup Profiles. A user account deletion would cascade its `startup_profiles`, sessions, and membership rows, but this codebase exposes no account-deletion endpoint.

```mermaid
sequenceDiagram
    participant Owner
    participant API
    participant Graph as LangGraph Store and checkpoints
    participant DB as Application PostgreSQL
    Owner->>API: DELETE Workspace as owner
    API->>Graph: Delete Workspace namespaces and threads
    Graph-->>API: Cleanup complete
    API->>DB: Delete scoped documents and usage
    API->>DB: Delete Workspace row
    DB-->>API: Cascade memberships and share tokens
    API-->>Owner: Success
```

The order matters: graph cleanup runs before relational deletion so a failed cleanup leaves a retryable Workspace rather than inaccessible graph data.

## Failure modes and safe changes

- An unknown or non-member Workspace returns 403; a signed-out request returns 401. The API never silently creates a Workspace from an id. The browser may create a first Workspace for a signed-in account with no existing entries.
- Viewers can read but cannot edit, run Actions, or use editor-only operations. Owners alone manage members and share links. The frontend reflects roles, but server-side dependencies enforce them on each request.
- Invalid PATCH fields or model values are rejected rather than partially persisted. Ordinary PATCH cannot overwrite `id` or backend `agent_data`.
- Autosave failures retain edits for Retry and local backup when storage is available, but there is no guaranteed unload flush. A `saveNow` caller must handle rejection before relying on an Action's server-side inputs.
- Concurrent saves preserve independent changed root keys, not edits within the same nested root value. Do not treat the row lock as a recursive merge or same-key conflict-resolution mechanism.
- RAG keyword retrieval remains available without embeddings, but vector relevance is unavailable. Global documents are visible to all Workspaces; project-specific knowledge needs a nonempty Workspace id and call-specific text needs the correct call reference.
- Reindexing covers consortium projects/publications and the selected call's Project list, not all Workspace data. Keep storage scope and retrieval filters aligned when adding an ingestion path.
- Workspace JSON, memories, Project list entries, graph checkpoints, usage, RAG rows, and external cache entries are separate persistence surfaces. Choose the correct owner and update path when changing any of them.

## Focused tests

`backend/tests/test_accounts.py` exercises registration/sign-in, hashed password/session storage, session expiry behavior, authenticated route coverage, and 401/403 behavior for anonymous and non-member users. `backend/tests/test_roles.py` covers viewer/editor/owner permissions, owner retention, membership changes, and concurrent saves of different Workspace fields plus a simultaneous Workspace and `agent_data` edit. `backend/tests/test_draft_work_plan.py` covers merging distinct `agent_data.pending` run entries and removing only the finishing run. `backend/tests/test_share_tokens.py` exercises joining, role scope and non-demotion, expiry/revocation, one-time token secrecy, and concurrent joins. These tests cover the access contract and selected race behaviors, not every possible concurrent update.

`backend/tests/test_api.py` checks default Workspace creation, partner patching consumed by eligibility, unknown-field rejection, missing-Workspace refusal, and general-rule target options. `backend/tests/test_call_scope.py` checks target-specific shelving/restoration, target-specific chat ids, per-call memory filtering, and exclusion of other calls' indexed call text (including the empty-call case). `backend/tests/test_v15_backend.py` covers per-call Project list isolation and replacement of the Workspace knowledge projection during reindex. `backend/tests/test_preview.py` exercises saved preview results without LLM access and template-based preview chat; its chat assertion does not test checkpoint-backed history. `backend/tests/test_v02_backend.py` verifies RAG chunk/dedup behavior and keyword search without LLM embeddings, including global visibility and Workspace isolation. The autouse settings fixture clears external credentials and leaves `DATABASE_URL` empty; a session fixture supplies temporary embedded PostgreSQL and `clean_db` truncates application tables between tests. Test coverage is selected evidence, not a claim that all lifecycle cases have integration tests.
