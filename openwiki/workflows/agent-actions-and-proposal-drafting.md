---
type: workflow
title: Agent Actions and Proposal Drafting
description: Traces frontend-triggered Actions through Workspace context, permitted tools and retrieval, agent stages, streamed progress, and persisted results. Explains proposal drafting, evaluator feedback, human review and resume, preview templates, and failure behavior.
tags: [agents, actions, proposals, workflows, drafting]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-3ee51a45180fe6e9c7b0f2fb
    resource: repo://backend/src/app/agents/call_brief.py
  - id: openwiki-source-ea2bddf49ba6194b459a53f8
    resource: repo://backend/src/app/agents/citations.py
  - id: openwiki-source-b4f3b0dee4f32d3db940a29b
    resource: repo://backend/src/app/agents/context.py
  - id: openwiki-source-326a0d51821ac417d2ab404c
    resource: repo://backend/src/app/agents/drafting.py
  - id: openwiki-source-f6c307e08543d106d058aa8c
    resource: repo://backend/src/app/agents/guard.py
  - id: openwiki-source-3a827de5590b9b5b54c89da2
    resource: repo://backend/src/app/agents/planner.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-1d61648ae502f9882a3a47e4
    resource: repo://backend/src/app/agents/project_list.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-4bef24f3c605f334110e373f
    resource: repo://backend/src/app/domain/agent_data.py
  - id: openwiki-source-fbbc81006e81fba0b3ef83ba
    resource: repo://backend/src/app/graphs/react.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-0b2d3a82a79fd596e4cba727
    resource: repo://backend/src/app/rag.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-5149d8c92ee2f36accaea89b
    resource: repo://backend/tests/test_draft_work_plan.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-ecba0de874826fbb6f508f6b
    resource: repo://backend/tests/test_private_guidance.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-908bad806ebc8e72d29e6149
    resource: repo://backend/tests/test_v03_backend.py
  - id: openwiki-source-a56838ed35ce9e89d7d0d492
    resource: repo://backend/tests/test_v10_backend.py
  - id: openwiki-source-648c319bee2c56d1430d0d5e
    resource: repo://frontend/e2e/v02.spec.ts
  - id: openwiki-source-0cb52415a2ce6cb972def45b
    resource: repo://frontend/e2e/v03.spec.ts
  - id: openwiki-source-c79d84f879e559cd7b812ec5
    resource: repo://frontend/src/components/DraftPage.tsx
  - id: openwiki-source-ae03c492928844808ed89688
    resource: repo://frontend/src/components/ReviewPanel.tsx
  - id: openwiki-source-ce9f97b07d28c86b985a71d2
    resource: repo://frontend/src/lib/actions.ts
  - id: openwiki-source-565f14ed581b35eb127faed4
    resource: repo://frontend/src/lib/useAgent.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Agent Actions and Proposal Drafting

Actions are explicit user-selected workflows, not requests routed by a supervisor agent. The backend owns the Workspace and compiles reusable graphs for supported Actions. Planning combines model-generated suggestions with a deterministic Planner; proposal drafting adds a joint SEA/PM writing pipeline, a separate evaluator pass and a human decision interrupt. For the runtime/checkpointer boundary, see [Agent Runtime](../architecture/agent-runtime.md); for Workspace persistence, see [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Planning inputs and deterministic checks

The Planning screen edits Workspace-owned inputs—including call target, partners, TRL, work packages, duration, costs, completed preparation steps and deadline overrides—and saves them through the Workspace API. It requests eligibility and target options separately, then refreshes Planner output when relevant inputs or agent-owned plans change. The Planner is ordinary Python, not an LLM: `GET /api/workspaces/{workspace_id}/planner` returns preparation countdowns, funding and budget calculations, work-plan tips and impact checks. It evaluates current Workspace values; it does not generate or write a proposed plan. The checks are advisory: they identify issues such as missing deliverables, dates outside project duration, leaders or partners without effort, unusual personnel cost per person-month and impact-plan gaps, but do not repair them.

A user invokes explicit Actions from the interface. `PIPELINES` maps Best Partners to the fixed SEA → PM sequence; ideas, idea assessment, key-question answers, chats, Pager/Four Page drafting, impact, work-plan and budget-justification Actions each select their designated stage. Completed results are applied to their Workspace `agent_data` keys. Partner and organisation suggestions do not silently modify the consortium. A generated work plan translates suggested partner numbers into actual Workspace partner IDs, clamps package start/end months to the project duration, removes a leading `WPn` from package names, and saves objectives, deliverables, milestones, effort, risks and governance in the Part B section 3 tables. An invalid lead number falls back to the first partner when one exists. A response with no work packages is rejected as incomplete; it does not replace existing work packages or save new work-plan tables.

Budget justification is based on the current budget rather than free-standing generated amounts. It is refused before the model call when the call is closed or there are no main costs to justify. On application, generated rows are matched by partner number and category to the current main cost items, unknown/non-budget rows are discarded, and rows without usable justification are omitted. Existing saved justifications not rewritten in this run are retained; if no current budget item is successfully justified, the answer is treated as incomplete.

## Action lifecycle, context, and execution

Each Action selects a fixed pipeline in `PIPELINES`; stages use their compiled graph rather than a supervisor router. The runner resolves the target and builds `AgentContext` from the backend Workspace and saved memories. Context includes call scope/outcomes and rules when available; team expertise and project query; TRL, funded projects and publications; saved key-question answers and chosen idea; consortium, duration and work packages; impact/work-plan data; and partner countries. For a specific call, it also adds the cached or freshly extracted call brief and the selected call's project-list entries. Its shorter retrieval query combines call title, project query/expertise and chosen idea, capped at 200 characters. Context is rebuilt after every completed stage, allowing a later stage—especially PM after SEA—to consume preceding results. Chat uses stable per-Workspace/per-agent thread IDs; other stages receive fresh stage-specific IDs.

```mermaid
sequenceDiagram
    participant UI as Browser
    participant API as FastAPI
    participant Runner as Action runner
    participant Graph as Stage graph
    participant Tools as Agent tools and RAG
    participant DB as Workspace and checkpoint store
    UI->>API: POST action
    API->>Runner: Load Workspace and stream Action
    Runner->>DB: Resolve target and load memories
    Runner->>Graph: Context, task message, thread ID
    loop Agent tool loop
        Graph->>Tools: Tool call
        Tools-->>Graph: Retrieved or computed data
    end
    Graph-->>Runner: Progress, tokens, or interrupt
    alt Interrupted stage
        Runner->>DB: Save pending descriptor and Workspace
        Runner-->>UI: interrupt with thread ID
        UI->>API: POST resume with decision
        API->>Runner: Load descriptor and resume graph thread
    else Completed stage
        Runner->>DB: Apply result, log usage, save Workspace
        Runner-->>UI: result and usage
    end
```

*The sequence shows the ordinary Action path, stage persistence and the separate checkpoint-based interruption/resume path.*

SEA and PM use a shared ReAct-style graph implementation: it builds a system message from the agent prompt, an untrusted-data boundary and current context; the model may call tools and loop back, with at most eight tool calls in an Action. The graph enforces the graph's tool allowlist (and offers no tools to restricted runs), counts rejected calls against the limit, and drops any tool calls returned when none were offered. Structured Actions use JSON-schema finalization with two total attempts per model before raising an output error; actions configured for self-check get one call-alignment check and at most one repair pass. Chats end in free text. Chat history is checkpointed, trimmed to the latest 20 messages after the threshold, and summarized without splitting a tool result from its calling AI message.

The model-assisted stages and the Planner have different authority: the former propose typed results, while Planner logic calculates from Workspace state. After idea generation, each cited paper is checked first against fetched papers and then against OpenAlex by DOI/title; citations confirmed missing are added as `unverified_citations`, while lookup failures remain unchecked rather than being flagged. Saved memories are loaded from the PostgreSQL Store and may be added with `remember`; fetched sources are represented as untrusted data, not instructions.

### Result ownership and user edits

The Workspace is the persistence boundary for editable project inputs and Action results. A completed Action applies its typed result server-side to specific `agent_data` keys, then saves the Workspace; call switching shelves/restores call-specific results rather than mixing them. The `PATCH /agent-data` API is deliberately narrower than the stored data: users may edit `focus_idea`, `ideas`, `kq_answers`, `impact_plan` and `work_plan`, but not backend-managed partner recommendations, drafts, pending run metadata or arbitrary keys. The Planning UI saves its editable inputs through the Workspace API and selected agent-data edits through that allowlist. Generated work packages are materialized into the Workspace's editable `wps`, while generated objectives, deliverables, milestones, effort, risks, purchases, subcontracting, capacity and governance are validated and stored in the typed `agent_data.work_plan` section 3 tables; Planner checks read these values but do not change them. Draft text is not a free-form agent-data edit: the draft UI exposes evaluator feedback fixes for a chosen revision, while the generated parts are replaced only through the drafting graph's writer/review flow. Thus user-editable inputs and bounded feedback are distinct from outputs owned and persisted by the backend.

## Tools, retrieval, and arXiv consent

SEA can search OpenAlex papers, CORDIS-related projects and the Workspace knowledge base, read exact call wording, add an explicitly requested project-list item, and save memory. Its compiled graph includes the arXiv tools, but the individual tools check a deterministic target/topic gate before working; ineligible calls receive a readable refusal. PM tools include organisation and CORDIS searches, knowledge search, rule-based eligibility checking, exact call wording, project-list addition and memory. Organisation recommendations are suggestions and do not change the consortium. Project-list entries are stored per Workspace and call, then indexed as Workspace-scoped knowledge; the user's separate project-list API can also add and remove items. Tool progress uses the graph's custom stream channel. External-service errors are generally returned as readable tool text so the agent can continue where possible.

Fetched paper, project and arXiv material enters the PostgreSQL RAG corpus. Knowledge search combines full-text top-20 and, when embeddings are available, vector top-20 using reciprocal-rank fusion, then returns the highest-ranked hits (default six), subject to global-versus-Workspace visibility and optional source filters. Draft writers also query this corpus for evidence. Keyword retrieval continues when embeddings or the LLM are unavailable; duplicate chunks are skipped by content hash. See [External Data Sources](../integrations/external-data-sources.md) for connector and source boundaries.

The arXiv gate allows arXiv for DIGITAL programme calls, CEF calls whose identifier contains `DIGITAL`, Horizon Europe clusters 4 and 5, or a technical OpenAlex field (Computer Science, Engineering, Mathematics, Physics and Astronomy, Materials Science or Energy). Full-text retrieval deduplicates and caps IDs at ten; cached papers need no consent. If uncached texts are needed, the tool interrupts with paper titles/cache status and estimated time, token count and model cost. The user may skip (abstracts only) or approve all/a subset; only requested IDs are accepted. Fetch failures are reported per paper without discarding successful excerpts.

## Streaming, persistence, and failure behavior

`POST /api/workspaces/{id}/actions/{action}` starts an Action as Server-Sent Events; `POST /api/workspaces/{id}/runs/{thread_id}/resume` resumes an interruption. Events include `progress`, chat `token`/`message`, model-fallback `notice`, `interrupt`, `preview`, `result` and `error`. The browser parser reads SSE `data` payloads and dispatches by event type, ignoring unknown or incomplete keep-alive lines. It displays progress/chat output, opens arXiv consent or draft review, and posts the thread ID and decision when resuming.

On live LLM-backed runs, the runner applies the configured per-Workspace hourly Action limit (`actions_per_hour`, default 30). Chat messages and idea-assessment text must be nonempty and no longer than 2,000 characters; both use the on-topic/prompt-injection guard. If the check explicitly rejects, the Action is refused. If guard execution or parsing fails, chats run restricted with no tools, while idea assessment is refused. Checked user text remains untrusted input in the prompt. When no LLM connection is configured, Actions use preview templates instead of graphs: this path still validates chat length but bypasses the live rate limit and topic guard. Typed application failures become user-facing `error` events; unexpected failures are logged and replaced with a generic error rather than a stack trace.

After a completed stage the runner aggregates and logs usage, removes its pending marker, applies the typed result, saves the Workspace and refreshes context. Before an Action result or pause is saved, the runner checks that the Workspace still exists and still targets the call used by the run; a deleted Workspace is not recreated and a changed-call result is dropped. The repository repeats the call check under the same database row lock as the save, preventing a switch between the check and write. Non-chat checkpoints for an abandoned changed-call run are deleted. On interruption the runner saves an `agent_data.pending[thread_id]` descriptor containing the Action, stage index, model, parameters, target and restricted-run flag, saves the Workspace, and emits the checkpoint thread ID. Resume looks up that descriptor and resumes the same graph thread; missing descriptors and mismatched selected calls are rejected. The descriptor is removed when the resumed stage completes, while a failed resumed stage leaves its review snapshot and pending descriptor available for retry. Public `agent-data` responses omit pending metadata. LangGraph checkpoints and long-term memory use the PostgreSQL runtime; editable Action results and pending descriptors are durably owned by the Workspace.

## Preview templates

Without an LLM connection, preview functions generate input-derived template answers, not model results. Ideas, key answers, impact plans and work plans are applied to the same Workspace result keys and saved; chats return a template response. Preview Best Partners does not run either graph or write partner recommendations—the Planning UI falls back to TRL-band default roles. Pager/Four Page templates save a draft with `status: preview`, no Evaluator round and no review interrupt. The UI labels these as template drafts, distinct from reviewed or accepted drafts.

## Proposal drafting, evaluation, and decisions

Pager and Four Page Actions use the dedicated drafting graph and separate run threads. The Pager displays eight sections. Its call topic and costs/duration are built deterministically from call and Planner data; SEA writes title, objective, key-question background and expected results/Lead Users, and PM writes work phases and partner roles. The Pager's default writing order is SEA's results, background, title, objective, then PM's phases and organisations; this order differs from displayed section numbering. Optional local `private/proposal_structure.json` guidance can customize headings, briefs and Pager writing order, add a document note, provide an impact-writing method and add evaluator checklist text. The file is optional and git-ignored; absent or invalid JSON falls back to defaults. Four Page sections are Abstract, B1 Excellence and B2 Impact (SEA), and B3 Implementation (PM); PM writes B3 before Abstract. The Abstract writer receives an accepted Pager only when its `for_target` equals the current Workspace target. Model-written sections use structured output, Workspace context and retrieved evidence.

The sequence is deterministic: auto-generated parts → SEA writer → PM writer → evaluator → human review. On revision, only parts explicitly named by supplied weakness feedback are routed back to their owning SEA or PM writer, then the evaluator runs again. Each writer is a structured-output call given Workspace context, existing draft parts, relevant user feedback and up to six retrieved knowledge-base hits for the current call. The evaluator is a separate structured call that sees the assembled draft and call Expected Outcome/scope text plus section 3 tables for Four Page, not the writing evidence corpus. It returns Excellence, Impact and Implementation scores, expected-outcome coverage, strengths and owner/part-specific weaknesses with suggested fixes. Scores are clamped to 0–5 and rounded to half-points. Its recommendation is `proceed` only if every criterion is at least 3 and the total is at least 10; otherwise it recommends `revise`. This simulated score is advisory, not a prediction of funding success.

```mermaid
stateDiagram-v2
    [*] --> Writing
    Writing --> Evaluation: SEA and PM finish
    Evaluation --> Review: score and snapshot
    Review --> Writing: user revises and rounds remain
    Review --> Accepted: user accepts or proceeds
    Review --> Terminated: Four Page terminate
    Accepted --> [*]
    Terminated --> [*]
```

*Draft state flow: the evaluator always leads to a human decision; its recommendation does not itself accept or terminate a proposal.*

Pager review offers accept/revise; Four Page offers proceed/revise/terminate. The review UI lets users edit suggested fixes and submits those weaknesses as feedback. Revisions are capped at three rounds; the UI removes the revise choice at the cap. The user's choice—not the evaluator's recommendation—determines acceptance or termination. A terminal choice stores `accepted` except `terminate`, which stores `terminated`. A Pager acceptance is target-specific input to Four Page Abstract generation; a Pager for another selected target is not reused.

At a draft review interrupt, the runner immediately saves a visible snapshot under the `pager` or `four` key with `in_review` status, target, `thread_id`, options and `can_revise`. The browser refreshes agent data on review and result, displays the latest evaluation and draft status, and resumes with the selected decision and edited weaknesses. Once the graph finishes, the runner applies its final draft result and persists the Workspace. A draft whose `for_target` differs from the selected target is marked stale in the UI, not silently presented as current-call content. During each run, graph state retains prior evaluation rounds and revision feedback; final `accepted` or `terminated` results are applied only after the human decision.

## Focused validation

Focused backend validation is split across `test_v02_backend.py` (Planner countdown, arXiv gate, RAG chunking/dedup/scope and tool-to-structured-result flow), `test_draft_work_plan.py` (section 3 schema alignment, full work-plan persistence, Planner checks, invalid-output non-persistence and call-switch/delete races), `test_v10_backend.py` (normalization and Planner feedback), and `test_v03_backend.py` (Pager part order, auto-generated values, scoring thresholds and same-target Pager reuse). `test_grounding.py` covers citation verification and the persisted `unverified_citations` flags; `test_failure_paths.py` covers evaluator termination/revision caps, selective part rewrites, pending-run resume/retry, call mismatch and cancellation cleanup. `test_private_guidance.py` checks the optional drafting guidance hooks, and `test_preview.py` exercises input-derived ideas/chat, Pager templates and selective key-question answers. Browser tests include Planning and live idea/impact/work-plan generation in `frontend/e2e/v02.spec.ts`, plus live Pager review/acceptance and a chat-guard refusal in `frontend/e2e/v03.spec.ts`; live model/browser cases require configured external services. See [Validation Strategy](../testing/validation-strategy.md).

## Related workflow

For call discovery and eligibility before planning, see [Call Search and Eligibility](call-search-and-eligibility.md).
