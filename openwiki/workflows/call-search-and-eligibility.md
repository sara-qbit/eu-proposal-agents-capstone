---
type: workflow
title: Call Search and Eligibility
description: Traces how persisted workspace search inputs become Portal or example call results, filtered and ranked cards with cached eligibility badges, and how a separate call-specific check resolves and evaluates eligibility rules. Covers preview behavior, failure paths, persistence, and focused tests.
tags: [call-search, eligibility, workflow, funding-portal, ranking]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-965cc6f8f01a0788709d401a
    resource: repo://backend/src/app/agents/call_rules.py
  - id: openwiki-source-5ef4118e23e264a838849d5d
    resource: repo://backend/src/app/agents/eligibility.py
  - id: openwiki-source-43d476f5b6f4556d014f2d1e
    resource: repo://backend/src/app/agents/search.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-8188e61ce9e428cb78ccd979
    resource: repo://backend/src/app/clients/funding_tenders.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-908d5f6b42b84af133441e23
    resource: repo://backend/src/app/domain/calls.py
  - id: openwiki-source-12649b7ac1f8cf0b5258b731
    resource: repo://backend/src/app/domain/rules_table.py
  - id: openwiki-source-1c52d61998c9b54a7735287a
    resource: repo://backend/src/app/domain/workspace.py
  - id: openwiki-source-40f949c3f222d1556e9549b3
    resource: repo://backend/tests/test_api.py
  - id: openwiki-source-41c1864f1038e52b1bd9163c
    resource: repo://backend/tests/test_eligibility.py
  - id: openwiki-source-4dc09bbaca244759f710e7bc
    resource: repo://backend/tests/test_search_and_rules.py
  - id: openwiki-source-aee2431709c5b31c539b4abe
    resource: repo://frontend/src/app/eligibility/page.tsx
  - id: openwiki-source-4e786608e5eeb4e68dec0cef
    resource: repo://frontend/src/app/search/page.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Call Search and Eligibility Workflow

Call search and eligibility are related user journeys, but they do different work. Search retrieves and ranks calls, then attaches a quick consortium badge from rules already available without asking an LLM. Opening **Check eligibility** requests a separate assessment for that call; the selected call is temporary until the user saves it as the workspace target. The full check can extract and cache that call's conditions. Treat the search badge as a screening aid, not as the full call-specific assessment.

The workspace owns `search.query`, `search.extra`, programme/action/cluster filters, `search.only_eligible`, partner details, saved-call flags, and the selected eligibility `target`. Before search, the UI saves search inputs and partners; before an eligibility read, it saves partner edits. A call selected for a check through the `call` query parameter is temporary: checking it does not change `Workspace.target`. The Eligibility screen changes the workspace target only when the user chooses **Save**. See [Workspace and Persistence](../concepts/workspace-and-persistence.md) for workspace ownership and [External Data Sources](../integrations/external-data-sources.md) for the Portal boundary.

## Search request and ranking

```mermaid
sequenceDiagram
    participant UI as Search page
    participant API as Workspace API
    participant Agent as Search workflow
    participant Portal as Funding and Tenders Portal
    participant DB as Repository
    participant LLM as Embedding and text models
    participant RAG as Call document index
    UI->>API: PATCH persisted search and partners
    UI->>API: POST workspace search with model
    API->>Agent: run_search(workspace)
    Agent->>Portal: current open and forthcoming calls
    Portal-->>Agent: Calls or Portal error
    opt H2020 programme selected
        Agent->>Portal: Search closed H2020 calls using query words
        Portal-->>Agent: Closed learning calls
    end
    alt Portal unavailable
        Agent->>Agent: Use example calls and fixed example scores
    else Portal succeeded
        Agent->>DB: Upsert fetched calls
        opt Query present and LLM configured
            Agent->>DB: Load or store call embeddings
            Agent->>LLM: Embed query
            Agent->>DB: Read call similarities
        end
    end
    Agent->>Agent: Filter, score, evaluate cached rules, rank, cap at 20
    opt Live non-fallback and LLM ranking still enabled
        Agent->>RAG: Index expected outcome, scope, and conditions
    end
    opt Query present and LLM ranking available
        Agent->>LLM: Generate explanations for up to 10 cards
    end
    Agent-->>API: Cards, count, notice, usage
    API->>DB: Save last_search and usage when applicable
    API-->>UI: Search response
```

*The search sequence distinguishes live Portal retrieval, the offline examples path, ranking, and the later eligibility explanation.*

### Inputs and retrieval

The search screen sends its current workspace state to `POST /api/workspaces/{workspace_id}/search`; the frontend explicitly saves the search inputs and partners first. Initial page entry runs a search once. Programme, action type, cluster, and only-eligible filter changes trigger a debounced rerun; pressing Enter or the search button reruns after query or expertise text changes. Search actions are protected against stale responses in the UI: only the latest request may replace the displayed results, although older requests are not cancelled at the API. After a successful search, the API overwrites `agent_data.last_search` with the returned (top-20) card IDs, titles, and programmes, which feeds the eligibility target picker; it does not make every fetched or filtered-out Portal result a target option. The target picker also includes a resolvable current target. See [Workspace and Persistence](../concepts/workspace-and-persistence.md) for workspace ownership and [External Data Sources](../integrations/external-data-sources.md) for the Portal boundary.

Saved-call flags are distinct from `last_search`: the UI toggles `Workspace.saved[call_id]`, the workspace autosave persists that map, and each returned card reads its own flag. Saving a call does not pin it into search results or make it an eligibility target; the target options come from general rules, the last returned cards, and a resolvable current target.

`FundingTendersClient.current_calls()` requests open and forthcoming Horizon Europe, Digital Europe, and CEF topics. It pages in batches of 100, up to eight pages, and accepts records only when at least one of the expected-outcome or scope sections is nonempty. Portal responses are cached by request for 24 hours. If H2020 is enabled, search also requests up to 30 closed H2020 topics, using up to eight query words, and includes them for learning. Successfully fetched calls are upserted before workspace filters are applied. A content-hash change to a call's matching text invalidates its stored embedding; unchanged matching text preserves it.

An `ExternalAPIError` while retrieving calls switches the entire search to deep-copied `EXAMPLE_CALLS`, sets `fallback`, and returns the Portal's user-facing notice. The live calls are not upserted on this fallback path. In fallback, calls without shared query keywords are omitted when the query has words, and the remaining calls use fixed `EXAMPLE_SCORES`; this is a demonstration dataset, not a degraded live Portal result. A successful search replaces the workspace's `last_search` list with displayed cards after filtering, eligibility screening, and the 20-card cap. Portal API response caching and call/embedding/rule persistence are separate mechanisms.

### Filters, scores, and ordering

Programme filtering is active only for checked programmes in `search.progs`; if none are checked, no programme restriction applies. RIA, IA, and CSA can be disabled individually, while other action types are not excluded by those toggles. A non-`all` cluster requires an exact cluster match. Filtering happens before score computation. The frontend exposes H2020, DIGITAL, and CEF as programme toggles; Horizon Europe calls are included by the Portal retrieval but have no separate programme checkbox, so selecting one or more checkboxes restricts results to the checked programmes and may exclude Horizon Europe.

The matching phrase is `query` plus `extra`. Keywords are lowercased, split on whitespace and selected punctuation, deduplicated in order, and stripped of a fixed stopword set. Keyword overlap searches the call's title, cluster name, tags, expected outcome, and scope. With an idea and configured LLM access, embeddings are ensured for fetched calls, the idea is embedded, and the similarity is normalized to 0–1. The score combines normalized semantic similarity at 70% and keyword overlap at 30%, then rounds to an integer percentage. A scoring `AppError` leaves the search usable: it records a notice and switches to keyword-only scoring. Without LLM configuration, live calls also use keyword-only scores and return a preview-mode notice. If the idea is empty, a live result has no score.

Fallback examples always use their fixed scores rather than semantic or live keyword scoring. For a nonempty idea, a searched result set is sorted by score descending, with non-closed calls ahead of closed calls on equal scores. With no idea, calls are ordered with non-closed calls first and then deadline or ID ascending. `total` is measured after filtering and `only_eligible`, but before limiting the response to the top 20 cards. If enabled, `only_eligible` uses the quick badge's `ok` value.

For live, non-fallback results with LLM access, the agent indexes the top 20 cards' expected outcome, scope, and up to 6,000 characters of conditions as call documents for retrieval. For an idea with working embeddings, it also asks the structured text model for explanations for the first 10 ranked cards. Explanation failures add a notice without discarding cards. Missing explanations fall back to a concise shared-keyword sentence when keywords overlap. Search usage is returned and the API logs it when input tokens were consumed.

## Quick eligibility badges versus a full check

Every search card is evaluated against `cached_rules_for(call)`, which never calls the LLM. It uses embedded example rules when present, otherwise previously stored call rules, otherwise programme/action defaults. This keeps search badges inexpensive and available in preview mode, but a newly seen live call may still have only general rules at this point. `only_eligible` filters against this same quick evaluation; it does not force call-condition extraction.

The separate eligibility screen saves partner edits before reading `/api/workspaces/{workspace_id}/eligibility` and `/targets`. The target list starts with general RIA, IA, and CSA rules, adds calls recorded in `agent_data.last_search`, then adds a resolvable workspace target or requested `call` if not already listed. Choosing a result's **Check eligibility** action opens the page with `?call=<id>`; that request checks and offers the call without changing `Workspace.target`. The target becomes the workspace's selected call only on **Save**. Partner and target edits cause the frontend to rerun the check after a short debounce.

```mermaid
sequenceDiagram
    participant UI as Eligibility page
    participant API as Workspace API
    participant Rules as Call rules resolver
    participant DB as Repository
    participant Model as Structured model
    participant Eval as Pure evaluator
    UI->>API: PATCH target and partners
    UI->>API: GET workspace eligibility with model
    API->>Rules: resolve_target(target)
    alt General rule target
        Rules-->>API: Built-in general rules
    else Example call target
        Rules-->>API: Embedded example rules
    else Portal call target
        Rules->>DB: Read stored call and call rules
        alt Call rules cached
            DB-->>Rules: Cached rules
        else No cached rules
            Rules->>Rules: Build programme/action defaults
            opt Call is open and has conditions
                Rules->>Model: Extract conditions from at most 8000 characters
                Model-->>Rules: Typed conditions
                Rules->>DB: Save merged rules
            end
            Rules-->>API: Resolved rules
        end
    end
    API->>Eval: Evaluate rules against persisted partners
    Eval-->>API: Checks, verdict, and first issue
    API-->>UI: Eligibility response
```

*The full check resolves rules for one target, optionally extracts and caches call conditions, then runs a deterministic partner evaluation.*

`resolve_target` selects built-in general rules for `gen-RIA`, `gen-IA`, or `gen-CSA`; uses embedded rules for example calls; and loads Portal calls from the calls table. For a Portal call it reuses stored rules when available. Otherwise it starts with defaults from `general_rules_for` and, for an open call with conditions, asks the structured model to extract supported conditions from at most 8,000 characters. Confident supported conditions strengthen the base rules (for example, partner minimums, Member-State-only restrictions, or required organisation types); nonconfident conditions become quoted warnings for the user. Confident but unsupported conditions remain explanatory text marked as unchecked. Successfully merged rules are saved by call ID and reused on later checks.

If extraction raises `AppError`, the resolver returns the general rules with `call_rules_checked=False` rather than failing the eligibility request. Evaluation then includes a warning that only programme rules were checked. This unchecked fallback is not saved as call rules, so a later eligibility request can retry extraction; by contrast, successfully merged rules are cached and reused. A missing Portal call ID resolves to the general RIA target. A closed call gets closed rules and is reported as closed without ordinary checks; the UI presents it as a learning-only result.

### What the evaluator tests

`evaluate` is deterministic and consumes a `Rules` value plus current partner data:

- For open calls, consortium composition checks eligible partner count, distinct nonblank countries, and minimum Member-State count. Member States always count; associated countries count unless the rule is Member-State-only. Country status, not a country-name lookup, controls this calculation.
- It separately fails associated-country partners for Member-State-only calls, and other-country partners when `allow_other` is false. Allowed other-country partners can instead trigger a funding warning.
- Required partner types, Gender Equality Plan coverage for eligible university/research/public-body partners, uncertain call conditions, unchecked call rules, and blank country fields produce checks or warnings as appropriate. A warning alone does not make `ok` false.
- The first failed condition sets the short `issue` used by search badges; all checks are returned for the full screen. `ok` is false if any check has status `fail`. Closed rules return `closed=True`, `ok=False`, and an empty check list immediately.

These are rule-based checks, not a guarantee of legal eligibility: conditions outside the supported extraction kinds are explicitly not checked, and the UI directs users to read the full topic text. See [System Boundaries](../architecture/system-boundaries.md) and [Validation Strategy](../testing/validation-strategy.md) for broader responsibility and test context.

## Tests and change guidance

The focused tests in `backend/tests/test_search_and_rules.py` cover query tokenization and overlap, semantic ranking and generated explanations, keyword-only preview scoring, Portal-failure fallback, programme/action/cluster filters, condition merging, cached one-time condition extraction, and the no-LLM unchecked-rules path. `backend/tests/test_portal.py` checks topic parsing, stale records, pagination, Portal response caching, and the external-error message. `backend/tests/test_eligibility.py` exercises default composition, Member-State-only failures, named partners, required types, GEP failures, closed calls, warnings, and missing-country warnings. `backend/tests/test_api.py` checks persisted workspace updates, eligibility endpoint behavior, missing workspaces, and general target options; the UI flow and saved call interactions are implemented in `frontend/src/app/search/page.tsx`.

When changing the search card badge, preserve the boundary that search uses only cached/default rules; changing extraction policy belongs in the separate target-resolution path. When changing retrieval, keep Portal response caching, call upserts, and embedding invalidation coherent. When changing eligibility semantics, update the evaluator and its focused tests, and keep the distinction between failed checks and warnings visible in both the search badge and detailed result.
