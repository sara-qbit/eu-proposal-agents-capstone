---
type: concept
title: Workspace, Persistence, and Shared Knowledge
description: Explains how a Workspace is created, saved, switched between calls, and isolated from graph checkpoints, Store data, usage, and shared PostgreSQL records. Documents how global and workspace-local knowledge enters hybrid retrieval, including selected-call filtering.
tags: [workspace, persistence, state-management, database, rag, agent-memory]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-326a0d51821ac417d2ab404c
    resource: repo://backend/src/app/agents/drafting.py
  - id: openwiki-source-1d61648ae502f9882a3a47e4
    resource: repo://backend/src/app/agents/project_list.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-5827e049e3f368e3b3628b88
    resource: repo://backend/src/app/clients/http_cache.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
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
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-a94c890f49af6c006888b518
    resource: repo://backend/tests/test_call_scope.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-3ac17dafb75eec50d34cea93
    resource: repo://backend/tests/test_v15_backend.py
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
  - id: openwiki-source-bf04404809e776f90d2d89b5
    resource: repo://frontend/src/lib/workspace.tsx
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# Workspace, Persistence, and Shared Knowledge

A **Workspace** is the backend-owned project context used by search, eligibility, planning, and proposal agents. Editable project inputs and much of the agent-produced data are saved together as a PostgreSQL JSONB document. Other durable state has distinct owners: shared calls and external-response caches are global database records; RAG documents can be global or workspace-scoped; usage records, LangGraph run checkpoints, and long-term memories live outside the Workspace JSON. A Store also holds the per-call Project list. These boundaries determine which changes are shared, isolated, and durable.

See [System Boundaries](../architecture/system-boundaries.md) for component ownership and [Call Search and Eligibility](../workflows/call-search-and-eligibility.md) for how actions consume Workspace inputs.

## Workspace model and authority

`app.domain.workspace.Workspace` is the Pydantic schema at the API and persistence boundary. Its main groups are:

| Field group | Contents and role |
| --- | --- |
| `id`, `target` | Workspace identity and selected general-rule target or call. |
| `partners` | Consortium members with country, status, organisation type, and GEP indicator. |
| `search`, `saved` | Search criteria and per-call saved flags. |
| `trl_initial`, `trl_target`, `projects`, `pubs`, `key_answers` | Proposal background and answers used as agent context. |
| `duration`, `wps`, `costs`, `steps_done`, `deadline_override` | Work planning, budgets, progress flags, and call-specific date overrides. |
| `agent_data` | Flexible backend-maintained JSON for agent results and run metadata. |

Defaults produce a usable starter project: three partners, a `gen-RIA` target, four work packages, and baseline partner costs. `extra="ignore"` means unrecognized JSON keys are discarded by Pydantic model validation; it is not the same as the API PATCH policy. The frontend `Workspace` type is a client-side mirror, not the authority for accepted fields or persistence.

The workspace repository creates a 12-character hexadecimal id and stores the complete model dump in `workspaces.data` (JSONB), keyed by id. Saving upserts the complete model and updates `updated_at`. API `PATCH` loads the current record, overlays submitted **root** fields, validates the rebuilt Workspace, then saves it. Nested values such as `partners` and `search` are replaced at their root key, not recursively merged. `id` and `agent_data` submitted through this route are ignored; unknown root fields and invalid values are rejected. A target change has additional call-switch behavior described below. Agent code can change `agent_data` and save it itself. The separate `/agent-data` patch endpoint allows only designated user-editable result keys.

## Workspace identity and browser save boundaries

At provider startup the browser selects an id from the `ws` query parameter before `eu-agents.workspace` in local storage. It GETs that workspace, or POSTs a new one when no id is available. A GET for an unknown id returns a user-input error with field `ws`; the provider catches that specific error, creates a fresh workspace, and stores its returned id. Other errors are surfaced. The generated share link is the current origin with `/?ws=<id>`, so opening it resolves to that same persisted workspace. The model preference is separately stored under `eu-agents.model` and is not Workspace data. Storage access is guarded: if browser storage is unavailable, the current tab can still work but its local identity and model choice may not survive reload.

Workspace routes use the id as the lookup key and do not perform user authentication or per-user authorization. In this API design, possession of the share URL therefore provides access to the identified Workspace; its id is not a user-specific authorization boundary.

Interactive `WorkspaceProvider.update` edits are optimistic: displayed state changes immediately and root fields accumulate for a debounced PATCH (normally 500 ms). A changed `target` schedules the flush immediately instead, so call switching is not subject to that normal delay. The provider clears the pending patch before sending it; on failure it exposes an error but does not automatically requeue the patch. Neither timer is a guaranteed browser-unload flush. Actions requiring just-edited values must explicitly save their inputs before reading server-side Workspace state. Search does this for `search` and `partners`; eligibility saves `target` and `partners`. Other editing flows likewise call `saveNow` where they need an immediate server-side boundary.

```mermaid
sequenceDiagram
    participant Browser
    participant Provider
    participant API
    participant DB as PostgreSQL
    Browser->>Provider: start with URL or local identity
    Provider->>API: GET workspace id or POST create
    API->>DB: load JSON or insert defaults
    DB-->>API: Workspace data
    API-->>Provider: validated Workspace
    Provider->>Browser: remember id and expose share link
```

This shows identity resolution and the handoff from browser identity to the persisted Workspace.

```mermaid
flowchart TD
    Edit[Browser edit] --> Optimistic[Update visible Workspace]
    Optimistic --> Accumulate[Accumulate root fields]
    Accumulate --> Timer[Reset debounce timer]
    Timer --> Patch[PATCH workspace]
    Patch --> Validate[Backend overlays and validates]
    Validate --> Persist[Persist JSONB]
    Action[Search or eligibility action] --> Save[saveNow explicit input save]
    Save --> Read[Action loads canonical Workspace]
    Read --> Result[Return action result]
```

The debounced path is convenient autosave; the explicit `saveNow` path establishes the save-before-action boundary.

## Switching calls inside one Workspace

Changing `target` does not create a new Workspace. `switch_call` keeps top-level data that belongs to the selected call separate: agent results such as ideas, impact/work plans, partner recommendations, and key-question answers are shelved under `agent_data.by_call`; `key_answers` and editable `wps` are also saved with that call. Selecting a previously visited call restores its saved values, while a call with no saved results starts without those per-call results. Shared project inputs such as the consortium and `last_search` are not shelved. Empty call state is not needlessly saved. The API also removes a simultaneously submitted `key_answers` root patch when switching targets, preventing that patch from being applied to a different call's answer set.

Agent actions check `active_call` before running and switch back into a consistent state if top-level results do not match `target`. Chat history uses a stable graph thread id containing both Workspace id and agent and, crucially, the selected target; chat threads therefore do not mix across calls. Ordinary action stages instead use fresh thread ids. Long-term memories share a Workspace namespace but are tagged with a call id: context construction and the memory endpoint include facts for the selected call and facts tagged for all calls. The Project list is stored separately in a namespace containing Workspace id **and** call id.

```mermaid
flowchart LR
    Target[Select target] --> Switch[Switch call state]
    Switch --> Shelf[Save current call results and work packages]
    Switch --> Restore[Restore selected call results or start empty]
    Switch --> Persist[Save Workspace JSON]
    Persist --> Reindex[Reindex selected call knowledge]
    Target --> Threads[Use target-specific chat thread]
```

A target change preserves per-call Workspace fields and chat identity while refreshing indexed Workspace knowledge for the selected call.

## PostgreSQL ownership and shared versus scoped data

`init_db` creates the PostgreSQL schema idempotently, registers pgvector support, and opens the application pool. `DATABASE_URL` selects the database; if unset, the backend starts a local embedded `pgserver`. Application lifespan also initializes the LangGraph persistence runtime against the resolved database URL, and closes both runtimes at shutdown.

| Store | Scope and contents | Persistence boundary |
| --- | --- | --- |
| `workspaces` | One full Workspace JSONB document per id. | Editable inputs and most agent results; `updated_at` tracks saves. |
| `calls`, `call_rules` | Shared call records and resolved eligibility rules. | Not copied into each Workspace. Call embeddings are invalidated when matching text changes. |
| `api_cache` | External response bodies with key, source, and fetch time. | Shared cache, not keyed by workspace; each caller chooses freshness TTL. |
| `documents` | Chunked RAG text, metadata, full-text vector and optional embedding. | Empty `workspace_id` means global; a nonempty id scopes the row to that Workspace. |
| `usage_log` | Optional workspace id, action, model, input/output tokens, cost, timestamp. | Accounting and rate-limit data, not Workspace state. |
| LangGraph checkpoint tables | Graph state keyed by thread id. | Paused agent runs and persisted chat history/checkpoint state. |
| LangGraph Store | Long-term facts under `("workspace", workspace_id, "memories")`; Project list entries under `("workspace", workspace_id, "projects", call_id)`. | Separate from Workspace JSON and checkpoint thread state. |

### Shared external caches

The generic cached-GET helper builds a SHA-256 key from method, URL, and sorted request parameters, checks whether the row is newer than the caller-provided TTL, and fetches/stores on a miss. Secret parameters are added to the HTTP request but excluded from the cache key. Thus an API response can be reused across workspaces, while its freshness is controlled by the client using the helper rather than one global expiration setting. The `api_cache` table contains a `source` label and JSONB response body.

### RAG document scope and retrieval

RAG chunks are stored in one `documents` table. Insertion splits long text into overlapping chunks and deduplicates by a hash of source, reference, and chunk together with `workspace_id`; new chunks are embedded in batches when an LLM connection is available. If embedding raises an application error, insertion remains and keyword retrieval is still available. Search combines full-text ranking with vector ranking using reciprocal-rank fusion; vector retrieval is skipped when embeddings are unavailable or fail.

The query condition admits global rows (`workspace_id=''`) or rows whose id matches the requesting Workspace, optionally narrowed by source. In addition, callers can pass a `call_id`: call-source documents then have to match that reference, and an empty call id excludes call documents altogether. Agent knowledge search and drafting use the selected call id. This prevents one call's indexed text from appearing in another call's results while still allowing global papers, CORDIS projects, and arXiv material. Workspace-scoped documents from another Workspace are excluded by the workspace predicate.

The source and ingestion path determine whether a document is global or local. Search results for calls and tool-fetched papers, CORDIS projects, and arXiv content use the empty-id default and are global. The Workspace's own funded projects and publications, plus the current call's Project list, are indexed with the Workspace id and remain workspace-local. The Project list itself is per-call Store data; its RAG projection is refreshed by `reindex`. A Workspace PATCH involving `projects`, `pubs`, or `target`, and Project list create/delete requests, invoke that reindexing. Reindex deletes the Workspace's previous `funded_project`, `publication`, and `project_list` documents and recreates them from the current Workspace fields and selected call's list, avoiding duplicates and stale versions. In contrast, editing unrelated Workspace fields does not trigger reindexing.

## Agent data, checkpoints, memories, and usage

`agent_data` remains inside the Workspace JSON because actions read and update it alongside project inputs. For example, search stores a compact `last_search` list there, and the targets endpoint uses it for recent call options. Agent pipelines store structured results, draft review data, and pending interruption metadata there. On each completed stage, action code applies the result, saves the Workspace, then rebuilds context for the next stage. When a graph interrupts, pending action/stage/model/parameters are saved with the Workspace so its resume endpoint can reconnect that metadata to the graph thread. The `pending` key is omitted from the public agent-data response.

The graph runtime uses `AsyncPostgresSaver` as the compiled graphs' checkpointer and `AsyncPostgresStore` as the Store. Checkpoints are keyed with LangGraph thread ids: chat uses stable ids derived from Workspace id, agent, and target; ordinary action stages use fresh ids. The API chat-history route reads graph state by the stable chat thread id. The in-memory `AgentContext` map is separate runtime context, not serialized into the Workspace or checkpointer; action execution reconstructs context from the Workspace when starting or resuming.

An Action interruption has two persistence records: LangGraph checkpoints preserve graph execution state, while `agent_data.pending[thread_id]` in Workspace JSON preserves the action, stage index, model, parameters, and target needed by the API resume route. Draft-review interruption metadata is also copied into the stage result in `agent_data`. The pending key is excluded from public agent-data responses; resume looks up its metadata and passes the submitted decision back into the saved graph thread. Normal stage completion applies its result and saves the Workspace before a later pipeline stage rebuilds context. Workspace JSON alone is not the graph checkpoint, and a checkpoint alone does not provide the API's pending action metadata.

When no OpenRouter key is configured, `run_action` switches to preview templates instead of running graph stages. Preview results for ideas, key questions, impact plans, work plans, and proposal drafts are applied to `agent_data` (work plans also update editable `wps`) and saved to Workspace JSON before the final result event. Preview chat only returns a template message; it does not create graph chat history. Preview emits a notice, does not use the LLM, and returns zero usage; preview draft status explicitly distinguishes a template from an evaluated live draft. This is different from browser-only form state: a locally displayed edit is not durable until the provider's debounced PATCH or an explicit `saveNow` succeeds.

The `remember` tool writes a bounded fact to the Store namespace for the current Workspace and records whether it applies to the selected call or every call. Agent context construction reads those memories to provide remembered preferences/facts to agents. The list and delete-memory endpoints first validate that the Workspace exists and then access its Workspace memory namespace; listing includes current-call and all-call facts. Memory therefore has Workspace isolation and lifecycle independent of JSONB Workspace saves. Project list entries use another Store namespace keyed by call, so they persist across call switches without being stored in `agent_data` or sharing between calls.

Usage is also separate: search and eligibility log nonzero model usage, while agent stages log their stage usage; records include workspace id, action, model, token counts, and cost. The usage endpoint sums input tokens, output tokens, cost, and action count for one Workspace. The same usage log supports an hourly action limit, counting Workspace activity while excluding `guard`, `search`, and `eligibility_rules` actions.

```mermaid
erDiagram
    WORKSPACES {
        text id PK
        jsonb data
        timestamptz updated_at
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
    CALL_RULES {
        text call_id PK
        jsonb data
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
```

These application tables have distinct persistence roles; documents and usage rows carry workspace association, while LangGraph checkpoint and Store data are managed separately by its PostgreSQL runtime.

## Failure modes and safe changes

- Missing Workspace ids return a `ws` user-input error. Only the browser's initial-load flow automatically creates a replacement; ordinary API calls do not silently create one.
- A bad PATCH is rejected rather than partially saved. Unknown root keys produce a `422`; invalid nested model values fail Pydantic validation. PATCH cannot be used to overwrite `id` or backend `agent_data`.
- A failed debounced request leaves the user with an error but no automatic retry of the cleared pending values. A caller that must act on fresh state should explicitly save and handle failure before making the action request.
- RAG keyword search remains available without LLM embeddings, but vector relevance is unavailable. Global documents are visible to all Workspace searches; use a nonempty Workspace id for project-specific knowledge and the correct call reference for call-specific text.
- Reindexing applies to the Workspace's own funded projects/publications and the selected call's Project list; it does not turn all Workspace information into RAG documents. Preserve the workspace and call filters when adding ingestion or retrieval paths.
- Workspace data, memories, Project list entries, checkpoints, and usage are separate persistence surfaces. Agent results and pending API resume metadata require saving Workspace JSON; graph execution state uses checkpoint APIs, facts and Project list entries use Store namespace operations, and Workspace-local RAG documents require reindexing.
- When changing Workspace fields, coordinate the Pydantic model, frontend API type/editors, and context/action consumers. Do not expose backend-owned state through ordinary Workspace patches. When adding a knowledge source or ingestion path, explicitly choose global versus workspace scope and preserve the retrieval filters.

## Focused tests

`backend/tests/test_api.py` checks default Workspace creation, persistence of a partner patch as consumed by eligibility, rejection of unknown fields, missing-Workspace `ws` errors, and general-rule target options. `backend/tests/conftest.py` uses a session-scoped temporary embedded PostgreSQL server; its per-test `clean_db` fixture truncates workspaces, caches, calls, rules, usage, and documents. The autouse settings fixture clears LLM and tracing keys and leaves `DATABASE_URL` empty so tests use this temporary server; HTTP and LLM behavior is mocked in tests where needed, not globally replaced by a conftest mock fixture.

`backend/tests/test_call_scope.py` checks that switching targets shelves and restores call-owned results, key answers, and work packages while retaining non-call-scoped search state; it also verifies target-specific chat thread ids, per-call memory filtering, and exclusion of other calls' indexed call text (including the empty-call case). `backend/tests/test_v15_backend.py` checks that Project list items are isolated by call and that reindexing replaces, rather than duplicates, the Workspace's funded-project/publication/current-Project-list documents; its API test switches calls and verifies the matching Project list is restored. `backend/tests/test_preview.py` exercises saved preview-generated results without an LLM connection and checks that preview chat is template-based; it does not assert a chat-history checkpoint. `backend/tests/test_v02_backend.py` verifies RAG deduplication and keyword search without an LLM, including workspace isolation and global document visibility. These tests establish the API contract and representative persistence/isolation behavior without turning tests into a full integration inventory.
