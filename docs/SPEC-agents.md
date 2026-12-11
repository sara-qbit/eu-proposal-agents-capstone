# Sprint 3 spec: agents, data and versions

Built from the resolved tickets of the wayfinder map (GitHub issue #3). Each section names the
ticket that holds the full decision. Terms: `GLOSSARY.md`. Architecture: `docs/adr/0001-one-graph-per-action.md`.
Pages, texts and design: the mockup (`docs/mockup/eu-funding-agents-site/`), which this spec overrides
where they differ.

## 1. Architecture (#7)

- One compiled LangGraph graph per **Action**; agents written once in `backend/agents/<name>` and reused
  as nodes/subgraphs. No supervisor router.
- **Workspace** = backend-owned Pydantic model in its own PostgreSQL table. Graphs read it and write back
  only the fields they own. The selected model travels in `configurable.model`.
- Paused runs resume from the LangGraph **PostgreSQL checkpointer**, one thread per Action run.
- Node kinds: rule-based (Eligibility-Checker, Search fetch/filter, Planner); tool-calling agents
  (SEA, PM); single structured LLM call without tools (Evaluator, call-rule extraction, "why it fits").
- Exactly two `interrupt()`s: the draft review and the arXiv consent.

## 2. Models (#6, #22, amended 2026-11-16: all through OpenRouter)

One `OPENROUTER_API_KEY`; every model is called through OpenRouter's OpenAI-compatible API
(`ChatOpenAI(base_url=OPENROUTER_BASE_URL)`).

| Menu label | OpenRouter model id | Price / 1M (in/out) |
|---|---|---|
| gpt-6-luna (default) | `openai/gpt-6-luna` (always its cheapest provider) | $0.05–0.10 / $0.25–0.50 |
| Gemini | `google/gemini-3.5-flash-lite` | $0.30 / $2.50 |

Fallback-only models, not in the menu, answer in turn when the chosen model fails (cheapest first):

| Model | OpenRouter model id | Price / 1M (in/out) |
|---|---|---|
| Gemini 2.5 Flash Lite | `google/gemini-2.5-flash-lite` | $0.10 / $0.40 |
| Claude Haiku 5.5 | `anthropic/claude-haiku-5.5` (no `temperature`) | $0.10 / $0.50 |

All structured output uses `with_structured_output(method="json_schema")`. Embeddings are always
`openai/text-embedding-3-small` (1536 dims) through OpenRouter. Cost per Action comes from a price table in settings.

## 3. Data sources (#4, #5)

- **Funding & Tenders Portal** search API (key `SEDIA`) + per-topic topicDetails JSON. Status
  (Forthcoming / Open / Closed) is computed from deadlines, not the stale "Open" flag. Example calls
  are the offline fallback, labelled "Example call".
- **OpenAlex**: works, institutions, CORDIS Projects (awards with `provenance:cordis`). Resolve the topic
  once, then filter (search costs 10×).
- **arXiv**: max 1 request / 3 s; HTML full text first. Used only by the arXiv gate (§ 5.3).
- Every external response is cached in PostgreSQL.

## 4. Search Agent 🔭 (#8)

Fixed pipeline: fetch (Portal + filters, cached) → filter → score → "why it fits".
- Score 0–100 = 0.7 × embedding cosine([idea + expertise], [title + Expected Outcome + Scope])
  + 0.3 × keyword overlap. Top 20 shown.
- One structured LLM call writes 1–2 sentences "why it fits" for the top 10; ranks 11–20 show shared keywords.
- Eligibility badge from the Eligibility-Checker; "Only show calls my consortium qualifies for" hides failures.

## 5. Agents

### 5.1 Eligibility-Checker ✅ (#9)
- General-rules table in code: Horizon Europe RIA/IA ≥ 3 independent organisations from 3 different MS/AC,
  ≥ 1 in an MS; CSA 1 organisation from MS/AC; GEP for universities, research organisations and public
  bodies in MS/AC (Horizon Europe only); Digital Europe and CEF rules as in the mockup; closed calls = learning only.
- Call-specific conditions: one structured LLM call per call → cached Pydantic `CallRules`, each rule with
  a source quote and a confidence flag. Uncertain rules are not applied; the checklist shows
  "! Check this condition yourself" with the quote. No LLM → general rules only, with a note.
- The check itself is pure rules.

### 5.2 Scientific Excellence Agent ⚛️🤖 (#10)
- Reads the whole call and **decides the expertise the project needs**; proposes the minimum optimum
  partners; 3 ideas; the five key questions; chat; the impact plan (§ 7); draft parts (§ 6).
- Tools: `search_papers`, `find_cordis_projects`, `search_arxiv`, `fetch_arxiv_fulltext` (consent
  interrupt), `search_knowledge`, `remember`.
- **arXiv gate**: arXiv tools are bound only for Digital Europe, CEF Digital, Horizon Europe Cluster 4/5,
  or a call whose OpenAlex primary field is Computer Science, Engineering, Mathematics, Physics and
  Astronomy, Materials Science or Energy.
- Always fed: call title, conditions, Scope, Expected Outcomes, expertise, TRL, Funded Projects,
  publications, key-question answers, chosen idea, consortium ("Name (country)" / "Partner N (country)"),
  saved memories.
- Outputs: `ExpertiseNeeds`, `CorePartners`, `Ideas`, `KeyAnswers`, `ImpactPlan`, `DraftSections`.
  Paper-based claims carry citations (authors, year, title, DOI); people are named only there.
- ≤ 8 tool calls per Action, ≤ 10 arXiv full texts; at the limit it answers with what it has and says so.
- arXiv consent: the tool interrupts before fetching and shows paper titles, how many are cached, ~time
  and ~tokens ≈ € with the selected model; Approve all / tick a subset / Skip (abstracts only). No prompt
  when all are cached.

### 5.3 Project Manager Agent 🧭🤖 (#11)
- Manageable maximum, optional partners, roles, work package leaders, governance (steering committee;
  executive board if 9+ partners), budget split, risks, work plan (§ 7), chat, draft parts (§ 6).
- Real organisations: 2–3 per role from OpenAlex, ranked by evidence (CORDIS Projects + papers on the
  topic), filtered by country rules, mapped to organisation types, with the disclaimer
  "Data from OpenAlex and CORDIS. Organisations listed are suggestions only and are not affiliated with this website."
- Tools: `find_organisations`, `find_cordis_projects`, `search_knowledge`, `check_eligibility`, `remember`.
- Fed: SEA's context + SEA's core partners + work packages + duration + Funding Rules figures.
- Outputs: `PartnerPlan`, `Risks`, `WorkPlan`, `DraftSections`, `BudgetJustification` (capstone, § 15). ≤ 8 tool calls per Action.
- Best Partners Action: SEA then PM, in one graph.

### 5.4 Planner 🗺️ (#12)
Rule-based plain Python, rerun on every Workspace save (returns tips). Owns: work plan checks, the
🧰 Preparation countdown, 🤖💶 Funding Rules (rates, indirect costs, budget planner, check against the
call budget), and checks on Impact and Management and Implementation (§ 7).

### 5.5 Evaluator 🧑‍⚖️ (#13)
- Scores Excellence, Impact, Implementation 0–5 (half points); thresholds 3/5 each and 10/15 overall.
- Each Expected Outcome: covered / partly / missing, with the covering text.
- ESR-style strengths and weaknesses; each weakness names its section, owner (SEA/PM) and a fix.
- Sees only the draft and the call text. Scores are kept per round.

## 6. Drafts (#13)

**Drafting graph**: write the parts in order (SEA parts, then PM parts) → assemble → Evaluator →
`interrupt()` with the score card → the user edits the weaknesses if wanted, then revises (only the owning
agent rewrites flagged parts → evaluate again) or accepts. At most 3 revision rounds.

**Pager-Proposal**: 8 parts, shown in the written order and prepared in the order below:

```text
  SHOWN (written) ORDER                         PREPARED ORDER
  ┌──────────────────────────────────┐
  │ 1. Work Programme Topic and      │◄──────── ① start here
  │    Funding Scheme                │
  ├──────────────────────────────────┤
  │ 2. Title and Acronym             │◄──────── ④
  ├──────────────────────────────────┤
  │ 3. Objective of the proposal     │◄──────── ⑤
  ├──────────────────────────────────┤
  │ 4. Background to the proposal    │◄──────── ③
  │    (5 Key Questions)             │
  ├──────────────────────────────────┤
  │ 5. Expected Results and          │◄──────── ②
  │    'Lead Users' (Impact)         │
  ├──────────────────────────────────┤
  │ 6. Phases of the work            │◄──────── ⑥
  │    (simple list)                 │
  ├──────────────────────────────────┤
  │ 7. Organisations involved and    │◄──────── ⑦
  │    their roles (list)            │
  ├──────────────────────────────────┤
  │ 8. Expected costs and duration   │◄──────── ⑧ end
  └──────────────────────────────────┘
        │
        └──► also usable as: the consortium meeting agenda
                             the slides of a PowerPoint presentation

  Preparation path:  1 ──► 5 ──► 4 ──► 2 ──► 3 ──► 6 ──► 7 ──► 8
                    topic  results background title objective phases orgs costs
```

Who writes each part: 1 and 8 come from the call and Funding Rules (no LLM); 2–5 Scientific Excellence Agent (5 from the Impact tab); 6–7 Project Manager Agent.

**Four Page Proposal**: four one-page parts (~500–600 words each): Abstract (Pager format; the accepted
Pager when one exists), B1 Excellence (SEA), B2 Impact (SEA, accessible and persuasive, from the Impact tab),
B3 Implementation (PM, from the Management and Implementation tab). The review offers
**Proceed / Revise / Terminate**; the Evaluator recommends (proceed if every criterion ≥ 3 and total ≥ 10),
and the partners decide. An accepted Four Page can be revised again at any time.

```text
                              ┌───────────────────────┐
                              │  FOUR PAGE PROPOSAL   │
                              └───────────┬───────────┘
          ┌──────────────────┬────────────┴─────┬──────────────────────┐
          ▼                  ▼                  ▼                      ▼
   ┌────────────┐     ┌────────────┐     ┌────────────┐        ┌──────────────┐
   │  ABSTRACT  │     │     B1     │     │     B2     │        │      B3      │
   │            │     │ EXCELLENCE │     │   IMPACT   │        │IMPLEMENTATION│
   └─────┬──────┘     └─────┬──────┘     └─────┬──────┘        └──────┬───────┘
         │                  │                  │                      │
   ┌─────┴──────┐     ┌─────┴──────┐           │               ┌──────┴───────┐
   │ Evaluator  │     │ Objectives │           │               │ Work packages│
   │ matching   │     │     │      │           │               │      │       │
   │     │      │     │     ▼      │           │               │      ▼       │
   │ First read │     │ State of   │           │               │ Milestones & │
   │     │      │     │ the art    │           │               │ deliverables │
   │     ▼      │     │     │      │           │               │      │       │
   │ Panel      │     │     ▼      │           │               │      ▼       │
   │ meeting    │     │ Novelty    │           │               │ Risks ──►    │
   │            │     │     │      │           │               │ mitigation   │
   │ ─ ─ ─ ─ ─  │     │     ▼      │           │               │      │       │
   │ Problem    │     │ Concept &  │           │               │      ▼       │
   │ Objective  │     │ methodology│           │               │ Resources    │
   │ Novelty    │     │     │      │           │               │ (effort, €)  │
   │ Results    │     │     ▼      │           │               │      │       │
   │ Lead Users │     │ TRL x ─► y │           │               │      ▼       │
   │ Phases     │     │     │      │           │               │ Consortium   │
   │ Consortium │     │     ▼      │           │               │ roles        │
   │ Outcomes   │     │ Open science│          │               │      │       │
   └────────────┘     │ Data · Gender          │               │      ▼       │
                      └────────────┘           │               │ Management   │
                                               │               └──────────────┘
                                               ▼
 ┌────────────────────────────── B2 IMPACT ──────────────────────────────────────┐
 │                                                                               │
 │   ① Big picture ─► ② Stakeholder map / Value chain ─► ③ Lead Users            │
 │          (challenge)        (societal / technology)            │              │
 │                                                                ▼              │
 │   ⑦ Pathway ◄── ⑥ Partners ◄── ⑤ Partners ◄── ④ Next level                     │
 │      (steps,       (value chain)   (TRL steps)    (pilot · product ·          │
 │       timing)                                      service · policy)          │
 │        │                                                                      │
 │        ▼                                                                      │
 │   RESULTS ─────────► OUTCOMES ──────────────► IMPACTS                         │
 │   (deliverables)     (users · change)         (long-term change)              │
 │                                                   │                           │
 │                         ┌───────────┬─────────────┼──────────┬──────────┐     │
 │                         ▼           ▼             ▼          ▼          ▼     │
 │                      Society     Economy       Science   ┌─────────────────┐  │
 │                                                          │ Regional        │  │
 │                                                          │ National        │  │
 │                                                          │ European        │  │
 │                                                          │ International   │  │
 │                                                          └─────────────────┘  │
 │                                                                               │
 │   Expected Outcome (call) ─► our Result      KPIs · targets · years           │
 │   Dissemination · Exploitation · Communication      Barriers ─► removal       │
 └───────────────────────────────────────────────────────────────────────────────┘

        THREAD:   B1 Objectives ───► B2 Outcomes / Impacts
                        ▲                     ▲
                        └──── B3 Work packages┘

                              ╔═════════════════════╗
                              ║  Partners convinced? ║
                              ╚══════════╤══════════╝
                         YES ┌───────────┴───────────┐ NO
                             ▼                       ▼
                     ┌───────────────┐      ┌─────────────────┐
                     │ PROCEED       │      │ REVISE ─► loop  │
                     │ (keep updated)│      │ TERMINATE       │
                     └───────┬───────┘      └─────────────────┘
                             ▼
           First page of: Abstract · B1 · B2 · B3 (full proposal)
```

## 7. Planning sub-items (#14, #15)

**🌍 Impact**: four cards: Expected Outcomes → our results; Lead Users and target groups; pathway to
impact (outputs → outcomes → impacts, each with a KPI target and year); dissemination, exploitation and
communication measures (audience, channel, KPI). SEA Action "🌍 Generate impact plan"; all fields
editable; Planner checks (each Expected Outcome has a result, each KPI has a number, a DEC work package
exists). If empty when drafting, SEA generates it first.

**🗓️ Management and Implementation**: keeps duration, Gantt, work package editor and tips; adds per-WP
objectives, deliverables (D1.1, title, month, type) and milestones (MS1, title, month, verification);
person-months per partner per WP; risks; governance. PM Action "🗓️ Draft work plan"; all editable;
Planner checks (≥ 1 deliverable per WP, months within the duration, every partner has effort, leaders have
effort in their WP, effort vs personnel costs as a warning).

## 8. Memory (#16)

- One chat thread per agent per Workspace (SEA's shared across Best Partners, Best Idea and Impact),
  checkpointed in PostgreSQL; context = last 20 messages + a running summary.
- Long-term: `remember(fact)` → LangGraph PostgreSQL Store, namespace `("workspace", id)`, injected into
  every Action; a 🧠 Memory panel lists the facts, and the user can delete them.

## 9. RAG (#17)

One `documents` table (pgvector HNSW): call sections, OpenAlex abstracts, approved arXiv full texts,
CORDIS summaries (global); Funded Projects and publications (per Workspace). One chunk per abstract/
section/summary; full texts 800 tokens with 100 overlap; content-hash dedupe. `search_knowledge(query, sources?)`
= pgvector top 20 + PostgreSQL full-text top 20 → reciprocal rank fusion → top 6 with citations. Indexed on fetch.

## 10. Frontend (#18)

Next.js App Router + TypeScript, mockup CSS ported as is. Routes `/`, `/search`, `/eligibility`,
`/planning`, `/pager`, `/four-page`, `/full-proposal`. No accounts: Workspace id in localStorage +
share link `?ws=<id>`. Debounced autosave (~500 ms) returns Planner tips. SSE events `token`,
`progress`, `interrupt`, `error`; resume via `POST /runs/{thread_id}/resume`. Preview mode with templates
and the yellow note when no LLM is available.

## 11. Optional tasks (#19)

Must-haves: Hard 2 LangSmith + Medium 3 (v0.1); Hard 1 agentic RAG + Medium 2 memory (v0.2).
Also: Easy 3, Medium 1 (tokens and cost per Action), Medium 4 part (PostgreSQL + context hashing),
Medium 8 (security guard), Hard 5. Then: Hard 3 evaluation report (#20), Playwright end-to-end test,
LLM critique in the README.

**Security guard**: input length limits on every free-text field + an on-topic / prompt-injection check (polite
refusal) that fails closed (guard down: chats get a tool-less answer from Workspace data, an idea assessment is
refused). The security boundary is in code: each graph's tool allowlist and an 8-call tool budget per run
(`graphs/react.py`). Fetched text is still data, never instructions (stated in every prompt); 30 LLM Actions per hour per Workspace; the
model selector only on Overview.

## 12. Errors (#21)

| Error | User sees |
|---|---|
| `ExternalAPIError` (Portal) | "The EU Portal is not responding; showing example calls." |
| `ExternalAPIError` (OpenAlex/arXiv) | The agent continues without that source and says so. |
| `LLMOutputError` | One retry, then "The agent's answer was incomplete, please try again." |
| `UserInputError` | A message at the field. |
| No LLM key | Preview mode. |

## 13. Evaluation report (#20)

10 Q&A on 2 calls → Faithfulness, Answer relevancy, Context precision, Context recall; 8 tool scenarios →
tool selection, parameter extraction, answer quality; Evaluator first vs final scores for 2 drafts.
`uv run python -m eval.run` writes `docs/evaluation-report.md`.

## 14. Versions (#21)

| Version | Contents |
|---|---|
| v0.1 | Skeleton, DB, Workspace API, errors, LangSmith; Portal + Search; Eligibility; Next.js shell, Overview, Search, Eligibility pages |
| v0.2 | OpenAlex/CORDIS/arXiv + RAG; SEA, PM, memory; Best Partners, Best Idea, Preparation, Funding Rules |
| v0.3 | Pager + Evaluator + review; Four Page; tokens/cost; security guard |
| v1.0 | Impact, Management and Implementation, Full-Proposal "coming soon", README, evaluation report, Playwright, critique |

Each version: one branch + PR merged to `main`, tagged; `uv run ruff check`, `uv run ruff format --check`
and `uv run pytest` green.

## 15. Capstone additions (v2.x, synced in ticket 27)

| Area | What the code does |
|---|---|
| 🧭🤖 Project Manager | Stages `pm_partners`, `pm_work_plan` ("Draft work plan": the official Part B §3 tables, partners keyed by beneficiary number) and `pm_budget_justification` (each main cost item of the 🧾 Budget: what it pays for, which work package). Tools: `find_organisations`, `find_cordis_projects`, `search_knowledge`, `check_eligibility`, `read_call_section`, `add_to_project_list`, `remember`. |
| 🗺️ Planner | Also checks the Part B §3 tables and the 🧾 Budget (personnel from staff effort, subcontracting and purchase from the §3 tables, 25% indirect costs, funding rate by action type, check against the call budget). |
| 🚀 Find matches | Own graph `guard → rank_calls → find_organisations → explain` (`agents/startup_matches.py`): calls ranked by the Startup Profile, PM Organisations from matching CORDIS Projects (no people, no contact data), one structured call explains the fit. Guard down: ranked, no LLM text. Tool allowlist, `TOOL_BUDGET` 8. |
| 🚀 Draft outreach | Own graph `guard → draft` (`agents/startup_outreach.py`): a pitch email per ticked PM Organisation and a Capability Statement; facts from the saved profile; contact data removed; no tools. |
| Safeguards | The guard fails closed; tool allowlist and 8-call budget in code; request-scoped agent context; validated agent-data writes; 30 Actions per Workspace per hour; per-user hourly limits on Find matches and outreach; model IDs and prices checked against OpenRouter, fallback chain gpt-6-luna → Gemini 2.5 Flash Lite → Claude Haiku 5.5. |
| Accounts | Email + Argon2id password, Roles owner / editor / viewer on every route, expiring and revocable Share tokens, invite code, rate limits. |
| Observability | LangSmith tracing opt-in per Workspace, redacted (`tracing.py`); token use and cost per Action in `usage_log`. |
| Evaluation | Regression suite: 42 recorded cases in 9 suites (incl. prompt injection) replayed in every `uv run pytest`; `python -m eval.live` re-records them with two judges (`gpt-6-luna`, `claude-haiku-5.5`). Bias and grounding audit in `docs/bias-and-grounding-audit.md`; ethics in `docs/ethics-and-audit.md`. |
