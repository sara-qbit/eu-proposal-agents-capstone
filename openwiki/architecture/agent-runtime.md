---
type: architecture concept
title: Agent Runtime
description: Explains how user-selected Actions dispatch to compiled LangGraph stages, construct request-scoped context, stream typed events, and persist stage outputs. Covers tool and structured-output safeguards, human pauses and resume, previews, model fallback, and runtime resource lifecycle.
tags: [agents, LangGraph, runtime, actions, streaming, persistence]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-f924408b63f89024bfd24aab
    resource: repo://backend/src/app/agents/actions.py
  - id: openwiki-source-b4f3b0dee4f32d3db940a29b
    resource: repo://backend/src/app/agents/context.py
  - id: openwiki-source-326a0d51821ac417d2ab404c
    resource: repo://backend/src/app/agents/drafting.py
  - id: openwiki-source-f6c307e08543d106d058aa8c
    resource: repo://backend/src/app/agents/guard.py
  - id: openwiki-source-20ca6b25791927dd5e82fecf
    resource: repo://backend/src/app/agents/preview.py
  - id: openwiki-source-8db0559f9fb0e0f6bea60bec
    resource: repo://backend/src/app/api/main.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-f6161368a98db42d525298e4
    resource: repo://backend/src/app/domain/limits.py
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-fbbc81006e81fba0b3ef83ba
    resource: repo://backend/src/app/graphs/react.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-fa18f326a6ee2951d39b394c
    resource: repo://backend/src/app/llm.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-7cfac895bec7afe45a6f7773
    resource: repo://backend/tests/test_agent_context.py
  - id: openwiki-source-e6412d150457778d6fa12426
    resource: repo://backend/tests/test_budget_justification.py
  - id: openwiki-source-0695d564f671bc0e5897231d
    resource: repo://backend/tests/test_failure_paths.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
  - id: openwiki-source-8805376ddddfcc1357588a7b
    resource: repo://backend/tests/test_safeguards.py
  - id: openwiki-source-5193294efbcd853b0af545c9
    resource: repo://backend/tests/test_v02_backend.py
  - id: openwiki-source-908bad806ebc8e72d29e6149
    resource: repo://backend/tests/test_v03_backend.py
  - id: openwiki-source-dd50da3b20024c5a3cb6c4d4
    resource: repo://docs/adr/0001-one-graph-per-action.md
  - id: openwiki-source-0cb52415a2ce6cb972def45b
    resource: repo://frontend/e2e/v03.spec.ts
  - id: openwiki-source-c79d84f879e559cd7b812ec5
    resource: repo://frontend/src/components/DraftPage.tsx
  - id: openwiki-source-ce9f97b07d28c86b985a71d2
    resource: repo://frontend/src/lib/actions.ts
  - id: openwiki-source-565f14ed581b35eb127faed4
    resource: repo://frontend/src/lib/useAgent.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Agent Runtime and Graph Execution

An **Action** is a user-selected unit of agent work. The backend maps its key through an explicit pipeline table; there is no LLM supervisor choosing the work. A pipeline may run one compiled stage or, for **Best Partners**, SEA's partner-needs stage followed by PM's partner-plan stage. The runner supplies Workspace context, streams progress and outcomes, and applies live results to the backend-owned Workspace. The design rationale is in [ADR 0001](../../docs/adr/0001-one-graph-per-action.md); Workspace ownership and persistence are described in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Action dispatch and result contracts

`PIPELINES` in `backend/src/app/agents/actions.py` maps Action keys to registered stage keys. The stage registry is compiled lazily once and reused. SEA and PM stages share the ReAct graph builder but have stage-specific prompts, tool allowlists, and (for structured work) Pydantic schemas. Chat stages return natural language rather than a schema result. `pager` and `four` use the same drafting graph, but each run gets a fresh thread and a kind-specific draft state.

| Action key | Live stage sequence | Result application |
| --- | --- | --- |
| `best_partners` | `sea_partners` → `pm_partners` | Typed `PartnerNeeds`, then `PartnerPlan`; PM sees refreshed context after the SEA result is saved |
| `ideas` | `ideas` | Typed `Ideas`; at most three are retained and previous focus is cleared |
| `assess_idea` | `assess_idea` | Typed `IdeaAssessment`, with its key-question answers merged into existing answers |
| `key_questions` | `key_questions` | Typed `KeyAnswers`; selected keys, or all five by default, merge into existing answers |
| `impact` | `impact` | Typed `ImpactPlan` saved as `impact_plan` |
| `work_plan` | `work_plan` | Typed `WorkPlan` normalized into editable Workspace work packages and associated details |
| `budget_justification` | `budget_justification` | Typed cost-item justifications; requires budget items, keeps the first usable answer per current cost item, and preserves saved rows the agent did not rewrite |
| `chat_sea`, `chat_pm` | corresponding chat stage | Natural-language message in the selected agent's conversation for the current funding target |
| `pager`, `four` | corresponding draft kind | Shared drafting graph with writing, evaluation, and a human-review interrupt |

The frontend's Action keys and event union are defined in [`frontend/src/lib/actions.ts`](../../frontend/src/lib/actions.ts). Schemas constrain structured model output, while application code enforces additional invariants: empty `ideas` and `impact.outcomes` are treated as failed outputs; work-plan dates and partner leads are normalized to Workspace bounds; and a new SEA partner-needs result invalidates an old PM plan. The public agent-data response excludes the private `pending` run map, and the separate edit endpoint allows only selected user-editable keys.

## Runtime and context lifecycle

FastAPI lifespan configures optional tracing, initializes the database and LangGraph PostgreSQL runtime before serving requests, starts background model checks, and closes the check task, graph runtime, and database on shutdown. The graph runtime provisions an `AsyncPostgresSaver` for checkpoints and an `AsyncPostgresStore` for long-term memories from a shared connection pool. Graphs compile against the initialized checkpointer. The checkpointer owns resumable graph state; the Workspace row is a separate durable store for user/project inputs and Action outputs.

For a live Action, the runner validates the Action key and checks LLM availability. New live runs are subject to per-Workspace rate limiting; chat and idea-assessment messages are nonblank and at most 2,000 characters, and chat-like text passes a relevance and prompt-injection guard. Chat focus has a 500-character limit. The resume route caps its JSON decision at 20,000 characters, and the Action route caps the list of key-question selections at 500 characters. Resume skips the new-run rate limit and guard. The runner resolves the funding target, loads applicable memories, call brief and project-list context, then builds an `AgentContext` with model choice, project/call context and rules, prior results, search query, partner countries, and deterministic arXiv eligibility.

`AgentContext` is request-scoped in a Python `ContextVar`, not serialized into graph state or retrieved by thread ID. Graph nodes and tools read it through `current_ctx()`. The runner binds it around each streamed stage and removes it when that stage exits, including pause and failure; a resumed request rebuilds context from the then-current Workspace. This isolates concurrent requests and means changed Workspace data can inform a resumed stage. Chat threads are stable per Workspace, agent, and funding target; other stages get fresh thread IDs. Stable chat threads preserve conversation state without mixing different selected calls.

Tools receive graph configuration and can emit progress through LangGraph's stream writer. Their fetched text is framed as untrusted data. External-source tools catch `ExternalAPIError` and return its safe user-facing message as tool-result text, allowing the model to continue when possible. The SEA allowlist includes arXiv tools, but the model is offered tools only when the context's deterministic arXiv gate permits them; PM has its own tool set.

## ReAct execution and safeguards

The ReAct graph offers only its compiled tool allowlist, and the tools node enforces that allowlist again before execution. This is a code-enforced boundary, not merely prompt guidance. Each run has a shared budget of eight tool calls, including rejected calls. After the budget is spent the model is asked to answer without tools; excess calls are not run. Structured stages finalize with schema-constrained output and retry parsing twice per model before raising `LLMOutputError`. Selected structured stages also self-check call alignment and allow one correction round. Chat ends with unstructured text. When chat history grows past its retention threshold, older messages are folded into a running summary while the last 20 messages are kept; trimming avoids retaining a tool response without its requesting assistant message.

The input guard itself uses the selected model without fallback. If it rejects the text, the Action is refused. If the guard cannot judge the text or raises an error, the run fails closed: chat may continue in a restricted mode with no tools, while idea assessment is refused. Prompts still label user and fetched material as untrusted. These defenses complement rather than replace tool allowlists, budgets, and input caps.

## Model fallback and usage

The LLM layer retries passing provider errors such as timeouts, rate limits, and selected transient status codes on the same model before considering fallback. Model-not-found and selected provider failures can move to a fallback chain: the default model is first when a different model was selected, followed by configured fallback models that are not known missing. A malformed answer from a fallback model can also pass to the next model; an unusable answer from the originally selected model is surfaced instead of silently switching. The safety guard explicitly disables fallback.

Fallback notices are emitted in the stream before the next event (for chat, before the fallback's first token) and repeated as `model_notice` in the final result. Usage is attributed to the model that answered and accumulated from graph calls; stage usage is logged when a stage completes. Model and fallback configuration, connectivity checks, and tracing settings are covered in [Configuration and Runtime](../operations/configuration-and-runtime.md).

```mermaid
sequenceDiagram
    participant UI as Frontend
    participant API as FastAPI
    participant Runner as Action runner
    participant Graph as LangGraph stage
    participant PG as PostgreSQL
    UI->>API: POST Action or resume
    API->>PG: Load Workspace
    API->>Runner: Stream Action events
    alt LLM unavailable
        Runner->>Runner: Build template preview
        Runner->>PG: Save preview Workspace data
        Runner-->>UI: Preview and result events
    else Live Action
        Runner->>Runner: Validate, guard when applicable, build context
        loop Each pipeline stage
            Runner->>Graph: Input state and thread config
            Graph->>PG: Read or write thread checkpoint
            Graph-->>Runner: Progress, chat tokens, or interrupt
            alt Stage interrupted
                Runner->>PG: Save pending metadata and draft snapshot
                Runner-->>UI: Interrupt with thread ID
                UI->>API: POST resume decision
                API->>PG: Reload Workspace and pending metadata
                API->>Runner: Resume with decision
                Runner->>Graph: Command resume on checkpointed thread
            else Stage completes
                Graph-->>Runner: Final state
                Runner->>PG: Save usage and Workspace result
            end
        end
        Runner-->>UI: Action result and public agent data
    end
```

This request flow separates PostgreSQL graph checkpoints from Workspace data and shows preview as a separate path from live graph execution.

## Preview versus live execution

Preview is the deliberate path when `llm_available` is false, not a degraded execution of the live graph. It emits a `preview` notice and template-derived content, saves the Workspace, and emits a zero-usage `result` marked `preview: true`. Chat additionally emits a template `message`; ideas, assessment, key answers, impact, work plan, and drafts receive locally constructed data. Preview drafts do not run the evaluator or pause for review. Best Partners has no generated preview result: the page displays default TRL-band roles and the runner leaves generated agent data unchanged. The preview path precedes live rate-limit and guard checks; chat still has basic message validation while constructing its template reply. Because resume re-enters the availability check, losing LLM configuration while paused can produce a preview result instead of resuming the checkpoint. See [`test_preview.py`](../../backend/tests/test_preview.py).

## Streamed event contract and frontend behavior

The Action and resume routes return SSE. FastAPI serializes each event as JSON in `data` and uses its `type` as the SSE event name; the frontend parses the JSON type to route it. The event union in `frontend/src/lib/actions.ts` includes:

- `progress`: stage status or tool progress.
- `token`: incremental text from the chat agent node only; tool-call chunks and non-chat tokens are not surfaced as chat text.
- `message`: completed chat-stage answer or the template chat reply in preview mode.
- `notice`: a selected model failed and a fallback model took over.
- `interrupt`: graph pause value plus a runner-added `thread_id` needed for resumption.
- `result`: Action key, public `agent_data`, accumulated usage `{input_tokens, output_tokens, cost_usd}`, optional `model_notice`, and `preview: true` for preview results.
- `preview`: notice that the output is template-based and no LLM ran.
- `error`: safe code and user-facing message for an error while the SSE generator is being consumed.

`useAgent` routes progress to UI status, forwards token and message text to handlers, applies result data, formats live usage, and clears busy state on completion or error. An arXiv-consent interrupt opens a consent dialog and keeps the run busy for resume. The user can approve or skip and select IDs; the resume route posts that decision. Draft-review interrupts use a separate path: the draft page refreshes the persisted snapshot and resumes with a decision. An interrupt is not a completed result. Pager offers accept/revise; Four Page offers proceed/revise/terminate. Revisions are capped at three rounds.

## Pause, resume, and persistence

There are two human-pause boundaries. `fetch_arxiv_fulltext` asks for consent before fetching uncached papers, deduplicates and caps requested IDs at ten, and filters approved IDs to the bounded request set. Skipping returns an abstracts-only tool result. Drafting pauses after evaluation for human review. Both use LangGraph `interrupt()` and resume the same checkpointed thread with `Command(resume=value)`.

When a stage interrupts, the runner saves the Action key, stage index, model, parameters, and target in `Workspace.agent_data.pending[thread_id]`. For draft review it also saves a public snapshot, status, options, and revision eligibility. The Workspace is saved before the interrupt is yielded to the client. Resume reloads the Workspace and requires matching pending metadata and the same selected target; missing metadata or a changed target is rejected. It rebuilds `AgentContext` and resumes the checkpointed stage, then continues later pipeline stages. PostgreSQL checkpoint state preserves the graph execution; Workspace pending metadata tells the runner which Action and stage to continue.

```mermaid
stateDiagram-v2
    [*] --> Running
    Running --> Paused: arXiv consent or draft review
    Paused --> Running: resume with decision
    Running --> Persisted: stage completed and Workspace saved
    Persisted --> Running: another pipeline stage
    Running --> Complete: all stages completed
    Running --> Failed: stream error
    Paused --> Preview: LLM unavailable on resume
    Complete --> [*]
    Failed --> [*]
    Preview --> [*]
```

This lifecycle shows the pause/resume checkpoint and per-stage persistence; a preview on resume is possible if LLM availability changes.

When a stage completes, its accumulated graph usage is logged, pending metadata for its thread is removed, and chat emits its completed `message` or a structured result is applied. The Workspace is saved after each completed stage, and context is rebuilt before the next stage. Only after all pipeline stages complete does the runner emit the Action-level `result`. Thus PM can consume the preceding saved SEA result. A later failure does not roll back an earlier completed stage, and an incomplete Action does not emit a successful final result. A paused stage's accumulated usage is logged when it eventually completes. On resume, result usage aggregation covers stages completed in that resumed invocation; earlier completed stages have already been logged.

Chat history is retrieved from its LangGraph thread, not reconstructed from Workspace agent data. The Workspace and its JSONB-backed agent outputs remain the durable owner of user-visible Action results; the checkpointer separately owns resumable graph state. For Workspace editing and saves, see [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Errors, operations, and focused validation

Errors have distinct boundaries:

1. Errors raised while `safe_stream` is iterating, including runner `AppError`s such as unknown Actions, guard refusal, or structured-output failure, become SSE `error` events. Unexpected exceptions are logged with diagnostic detail and produce a generic user-facing error, not a stack trace.
2. Errors before an SSE response is established, such as Workspace loading or request-body validation, use FastAPI's HTTP JSON error handling. `AppError` responses include a field for `UserInputError` when present. Missing pending-run metadata is checked inside the resume generator and is therefore sent as an SSE error.
3. Network failures, non-OK HTTP responses, or unreadable/disconnected streams are converted by the frontend SSE reader into client-side error callbacks. Streamed server errors are parsed as typed events.
4. Some external-source failures are returned only as tool-result text; the graph may continue and report the limitation in its answer.

The configurable `actions_per_hour` limit (default 30) applies to new live Actions per Workspace. Its usage query excludes `guard`, `search`, and `eligibility_rules` records; guard usage is logged separately. Live resumed runs depend on the LLM connection remaining configured. Check [Configuration and Runtime](../operations/configuration-and-runtime.md) for database connectivity, model options and fallback configuration, CORS, and optional LangSmith tracing.

Focused automated validation includes:

- [`test_preview.py`](../../backend/tests/test_preview.py): preview events and representative locally generated results.
- [`test_v02_backend.py`](../../backend/tests/test_v02_backend.py): graph tool invocation, typed structured results, context-sensitive tools, result application, and deterministic arXiv gating.
- [`test_v15_backend.py`](../../backend/tests/test_v15_backend.py): call briefs, call-section and project-list tools, the one-retry self-check, and idea assessment.
- [`test_safeguards.py`](../../backend/tests/test_safeguards.py): guard fail-closed behavior, tool allowlists, eight-call budget, and input caps.
- [`test_agent_context.py`](../../backend/tests/test_agent_context.py): request-context isolation, cleanup, concurrent Actions, and arXiv/draft pause and resume context.
- [`test_v03_backend.py`](../../backend/tests/test_v03_backend.py): guard refusal, rate limiting, and draft structure/scoring helpers; [`frontend/e2e/v03.spec.ts`](../../frontend/e2e/v03.spec.ts) exercises live Pager review and chat refusal.
- [`test_budget_justification.py`](../../backend/tests/test_budget_justification.py): budget prerequisites, result normalization, and incomplete-output failures.
- [`test_model_checks.py`](../../backend/tests/test_model_checks.py): model health and model fallback behavior.

These tests do not replace checking the PostgreSQL-backed recovery path in the integration environment when changing pause/resume behavior. See [Validation Strategy](../testing/validation-strategy.md) for the broader test approach.
