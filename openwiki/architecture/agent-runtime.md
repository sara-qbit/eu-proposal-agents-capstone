---
type: architecture concept
title: LangGraph Agent Runtime and Action Contracts
description: Explains how workspace Actions dispatch to LangGraph stages or template preview, build run context, stream typed events, pause and resume through PostgreSQL checkpoints, and persist results and usage. Distinguishes frontend event handling and failure boundaries.
tags: [agents, LangGraph, runtime, actions, streaming, persistence]
verified:
  - by: openwiki/0.9.0
    at: 2026-11-18T21:41:54.008Z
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
  - id: openwiki-source-f376052837ac81b622f2b0e5
    resource: repo://backend/src/app/errors.py
  - id: openwiki-source-fbbc81006e81fba0b3ef83ba
    resource: repo://backend/src/app/graphs/react.py
  - id: openwiki-source-82b243ad61458ad6acee317b
    resource: repo://backend/src/app/graphs/runtime.py
  - id: openwiki-source-80d02c0fb9359984aa961b68
    resource: repo://backend/src/app/tools/agent_tools.py
  - id: openwiki-source-68438fb3ab831d26580ff285
    resource: repo://backend/tests/test_preview.py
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
generated: { by: "openwiki/0.9.0", at: "2026-11-18T21:41:54.008Z" }
---

# LangGraph Agent Runtime and Action Contracts

An **Action** is a user-selected unit of agent work. The backend routes its key through an explicit pipeline table; there is no LLM supervisor choosing what to run. A pipeline may run one compiled stage or, for **Best Partners**, SEA's partner-needs stage followed by PM's partner-plan stage. The runner supplies Workspace context, streams progress and outcomes, and applies live results to the backend-owned Workspace. The design rationale is in [ADR 0001](../../docs/adr/0001-one-graph-per-action.md); Workspace ownership and persistence are described in [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Action dispatch and result contracts

`PIPELINES` in `backend/src/app/agents/actions.py` maps Action keys to registered stage keys. The stage registry is compiled lazily once and reused; SEA/PM stages share the ReAct graph builder with stage-specific prompts, tools, and (for structured work) Pydantic result schemas. Chat stages return natural language rather than a schema result. `pager` and `four` use the same drafting graph, but each run has a fresh thread and a kind-specific draft state.

| Action key | Live stage sequence | Result application |
| --- | --- | --- |
| `best_partners` | `sea_partners` → `pm_partners` | Typed `PartnerNeeds`, then `PartnerPlan`; the PM stage receives refreshed context after the SEA result is saved |
| `ideas` | `ideas` | Typed `Ideas`; at most three are retained and previous focus is cleared |
| `assess_idea` | `assess_idea` | Typed `IdeaAssessment`, with its key-question answers merged into existing answers |
| `key_questions` | `key_questions` | Typed `KeyAnswers`; selected keys, or all five by default, merge into existing answers |
| `impact` | `impact` | Typed `ImpactPlan` saved as `impact_plan` |
| `work_plan` | `work_plan` | Typed `WorkPlan` normalized into editable Workspace work packages and associated details |
| `chat_sea`, `chat_pm` | corresponding chat stage | Natural-language message in the selected agent's conversation for the current funding target |
| `pager`, `four` | corresponding draft kind | Shared drafting graph with writing, evaluation, and a human-review interrupt |

The frontend's Action keys and event union are defined in [`frontend/src/lib/actions.ts`](../../frontend/src/lib/actions.ts). Typed schemas constrain structured agent outputs, but application code also enforces important invariants: empty `ideas` and `impact.outcomes` are treated as failed outputs, work-plan dates and partner leads are normalized to Workspace bounds, and a new SEA partner-needs result invalidates an old PM plan. The public agent-data response excludes the private `pending` run map; the separate edit endpoint allows only selected user-editable keys.

## Runtime and context lifecycle

FastAPI lifespan initializes the database and LangGraph PostgreSQL runtime before serving requests, then closes them on shutdown. The graph runtime provisions an `AsyncPostgresSaver` for checkpoints and an `AsyncPostgresStore` for long-term memories. Graphs compile against the initialized checkpointer. The checkpointer owns graph state; the Workspace row is a separate durable store for user/project inputs and Action outputs.

For a live Action, the runner validates the key and checks LLM availability. For new live runs it applies per-Workspace rate limiting; chat and idea-assessment messages are checked for nonblank content and a 2,000-character maximum, and chat-like user text passes a relevance/prompt-injection guard. Resume skips the new-run rate and guard checks. The runner resolves the current funding target, loads applicable memories, call brief, and project-list context, and builds an `AgentContext` containing model choice, project/call rules and context, prior results, search query, partner countries, and deterministic arXiv eligibility. Graph tools and nodes retrieve this context by thread ID from process memory, not from checkpoint state. On resume the runner rebuilds the context from the current Workspace and associates it with the paused thread again.

Chat threads are stable per Workspace, agent, and funding target (for example, changing the selected call changes the thread); other stages get fresh thread IDs. This keeps a conversation's LangGraph message state across messages without mixing calls. Tools get the context through `RunnableConfig` and emit progress with LangGraph's stream writer. Tool outputs are data for the model; fetched content is framed as untrusted data. External-source tools catch `ExternalAPIError` and usually return its safe message as tool-result text, which may let the model continue rather than failing the Action. The SEA tool set can include arXiv tools only when the deterministic context gate allows it; PM has a different tool set.

The ReAct loop increments a tool-call counter and, once the count reaches or exceeds eight, calls the model without tools and instructs it to answer from available evidence. Structured stages finalize with schema-constrained output and retry parsing at most twice before raising `LLMOutputError`. Some stages also run a call-alignment self-check with one correction attempt. Chat emits unstructured agent text. Its history is summarized when the message count exceeds the retention threshold, retaining recent messages and avoiding a tool result without its initiating assistant message.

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
        Runner-->>UI: preview and result events
    else Live Action
        Runner->>Runner: Validate, guard when applicable, build context
        loop Each pipeline stage
            Runner->>Graph: Input state and thread config
            Graph->>PG: Read or write thread checkpoint
            Graph-->>Runner: Progress, chat tokens, or interrupt
            alt Stage interrupted
                Runner->>PG: Save pending metadata and draft snapshot
                Runner-->>UI: interrupt with thread ID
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

This request flow separates the PostgreSQL graph checkpoint from the Workspace record and shows preview as a separate path from live graph execution.

## Preview versus live execution

Preview is a deliberate fallback when `llm_available` is false, not a degraded run of the live pipeline. It emits a `preview` notice and template-derived content, saves the Workspace, and emits a zero-usage `result` marked `preview: true`. Chat additionally emits a template `message`; ideas, assessment, key answers, impact, work plan, and drafts receive locally constructed data. Preview drafts do not run the evaluator or pause for review. Best Partners has no generated preview result: the page displays default TRL-band roles and the runner leaves generated agent data unchanged. The preview branch precedes live rate-limit and guard checks; chat still has basic message validation when creating its template reply. Because resume re-enters the availability check, losing LLM configuration while paused can return a preview result instead of resuming the checkpoint. See [`test_preview.py`](../../backend/tests/test_preview.py).

## Streamed event contract and frontend behavior

The Action and resume routes return SSE. The API serializes each event as JSON in `data` and uses its `type` as the SSE event name. The frontend parser dispatches on the JSON type. Events are:

- `progress`: stage status or tool progress.
- `token`: incremental text from the chat agent node only; tool-call chunks and non-chat tokens are not surfaced as chat text.
- `message`: completed chat-stage answer, and the template chat reply in preview mode.
- `interrupt`: graph pause value plus a runner-added `thread_id` needed for resumption.
- `result`: Action key, public `agent_data`, accumulated usage `{input_tokens, output_tokens, cost_usd}`, and `preview: true` for a preview result.
- `preview`: notice that the output is template-based and no LLM ran.
- `error`: safe code and user-facing message for an error while the SSE generator is being consumed.

`useAgent` renders progress, forwards token and message text to caller handlers, applies result data, formats usage for live completions, and clears busy state on result or error. An arXiv-consent interrupt opens a consent dialog and preserves the busy run for resume. The user can approve or skip and select IDs; the resume route posts that decision. Draft-review interrupts update review status, and the draft UI fetches the persisted snapshot before submitting its decision through `resumeAction`. An interrupt is not a completed result. Pager offers accept/revise; Four Page offers proceed/revise/terminate. Revisions are capped at three rounds.

## Pause, resume, and persistence

There are two human-pause boundaries. `fetch_arxiv_fulltext` asks for consent before fetching uncached papers, deduplicates and limits IDs to ten, and accepts only approved IDs from the requested set. Drafting pauses after evaluation for human review. Both use LangGraph `interrupt()` and resume the same checkpointed thread with `Command(resume=value)`.

When a stage interrupts, the runner saves the Action key, stage index, model, parameters, and target in `Workspace.agent_data.pending[thread_id]`. For draft review it also saves a public snapshot, status, options, and revision eligibility. The Workspace is saved before the interrupt is yielded to the client. Resume reloads the Workspace and requires matching pending metadata and the same selected target; missing metadata or a changed target is rejected. It rebuilds the AgentContext and resumes the checkpointed stage, then continues later pipeline stages. The PostgreSQL checkpoint preserves graph state, while Workspace pending metadata tells the runner which Action and stage to continue.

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

This lifecycle shows pause/resume and per-stage persistence; a preview on resume is possible if LLM availability changes.

When a stage completes, usage in its graph state is logged, pending metadata for its thread is removed, and chat emits its completed `message` or a structured result is applied. The Workspace is saved after each completed stage, and context is rebuilt before the next stage. Only after all pipeline stages complete does the runner emit the Action-level `result`. Thus PM can consume the preceding saved SEA result. A later failure does not roll back an earlier completed stage, and an incomplete Action does not emit a successful final result. A paused stage's accumulated usage is logged when that stage eventually completes. On resume, the result's usage aggregation covers the resumed invocation's completed stages; earlier pipeline stages were already logged when they completed before the pause.

Chat history is retrieved from its LangGraph thread, not reconstructed from Workspace agent data. The Workspace and its JSONB-backed agent outputs remain the durable owner of user-visible Action results; the checkpointer separately owns resumable graph state. For Workspace editing and saves, see [Workspace and Persistence](../concepts/workspace-and-persistence.md).

## Security, usage, and failure boundaries

The configurable `actions_per_hour` limit (default 30) applies to new live Actions per Workspace. The usage counter excludes `guard`, `search`, and `eligibility_rules` records; guard usage is logged separately. The guard refuses disallowed chat-like messages with `UserInputError` and fails open only if it raises an `AppError`. Prompts treat user and fetched material as untrusted data. External-source failures returned as tool results are distinct from Action failures.

Errors have separate channels:

1. Errors raised while `safe_stream` is iterating (including runner `AppError`s such as unknown Actions, guard refusal, or structured-output failure) become SSE `error` events. Unexpected exceptions are logged with diagnostic detail and produce a generic error event, not a stack trace.
2. Errors before an SSE response is established, such as Workspace loading or request-body validation, are FastAPI HTTP JSON errors. The `AppError` handler includes a field for `UserInputError` when present. Missing pending-run metadata is checked inside the resume generator, so it reaches the client as an SSE error.
3. A network failure or non-OK HTTP response is converted by the frontend SSE reader into a client-side error callback. Streamed server errors are parsed as ordinary typed events.
4. Some external-source errors are only tool-result text; the graph may complete and report the limitation in its answer.

Live resumed runs therefore depend on the LLM connection remaining configured. Model options, database connectivity, CORS, and optional LangSmith tracing are configured in backend settings and application lifespan; see [Configuration and Runtime](../operations/configuration-and-runtime.md).

## Focused validation

- [`test_preview.py`](../../backend/tests/test_preview.py) checks preview events and representative locally generated results.
- [`test_v02_backend.py`](../../backend/tests/test_v02_backend.py) covers graph tool invocation, typed structured results, context-sensitive tools, result application, and deterministic arXiv gating.
- [`test_v15_backend.py`](../../backend/tests/test_v15_backend.py) covers call briefs, call-section and project-list tools, the one-retry self-check, and idea assessment.
- [`test_v03_backend.py`](../../backend/tests/test_v03_backend.py) covers guard refusal, rate limiting, draft structure/scoring helpers; [`frontend/e2e/v03.spec.ts`](../../frontend/e2e/v03.spec.ts) exercises live Pager review and chat refusal.
- [`test_api.py`](../../backend/tests/test_api.py) covers Workspace/API error behavior. The cited automated tests do not directly exercise Action pause/resume checkpoint recovery; verify that lifecycle against the implementation and integration environment when changing it. See [Validation Strategy](../testing/validation-strategy.md) for the broader test approach.
