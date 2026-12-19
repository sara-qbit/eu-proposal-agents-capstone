# EU Proposal Funding Agents Supporters

## ▶️ Watch the walkthrough video (14 min)

[![Watch the 14-minute walkthrough on YouTube: EU Proposal Funding Agents, step by step, with the real call HORIZON-CL3-2027-02-CS-ECCC-03 (PQ-SHIELD) and EU Funding for Startups](docs/images/video-thumbnail.jpg)](https://www.youtube.com/watch?v=4Q1Rkdageg0)

**[▶️ Watch on YouTube](https://www.youtube.com/watch?v=4Q1Rkdageg0)**: the whole app, step by step, with one real example: the PQ-SHIELD proposal for the call
HORIZON-CL3-2027-02-CS-ECCC-03 (Secure PQC implementations, Cryptanalysis and Post-quantum Digital Trust, RIA), ending
with EU Funding for Startups.

## 📑 Capstone presentation slides (PDF)

**[📑 Open the slides (PDF, 17 slides)](docs/capstone-presentation-slides.pdf)**: the problem, the Pager and Four Page
Proposal, the solution, the six agents, architecture, AI techniques, data, demo, evaluation, security, ethics,
challenges and what's next.

## Problem statement

**1. Consortia spend too long on a single application.** Applying to one EU call takes 10 to 11
months: about 7 months of planning, which often starts before the draft call is published, then 3 to 4
months of preparation and writing once the final call is out. The planning months decide whether a
proposal can win. In that time the consortium must find partners who can deliver the call's Expected
Outcomes, learn what the EU has already funded (CORDIS) and what the latest papers say, and keep every
Expected Outcome, Scope item, eligibility rule and regulation in view. Each Horizon Europe call is long,
complex and has its own rules, so this work takes a huge effort, and when it falls short, strong ideas
miss out. Worse, while the team focuses on one application for most of a year, the organisation misses
other calls and chances. These long phases (planning, preparation and writing) need to be shortened and
managed better.

**2. Startups stay outside.** Startups with deep expertise rarely know which calls fit them or which
consortia to contact.

It is worth noting that EU funding programmes do not accept AI-generated proposals, so a useful tool
must support the people who write the proposal, and be trustworthy, safe, private and affordable.

![Life of an EU call application: about 7 months of planning, often starting before the draft call, then 3 to 4 months of preparation and writing after the final call](docs/images/eu-call-timeline.svg)

## Solution

![From the problems to the solutions: consortia and startups go through the agent engine; people stay in charge](docs/images/problem-to-solution.svg)

A team of AI agents that shortens and organises the long months of an EU application, so a consortium
spends less time on each proposal and can go after more calls.

**For consortia (problem 1):** the agents **find a real call** on the EU Funding & Tenders Portal,
**check the consortium's eligibility** with exact rules, **build the best consortium and idea** from real
CORDIS projects, papers and organisations, **plan the project** (impact, work plan and budget, in the
official Part B tables) and **write a first Pager-Proposal and Four Page Proposal**, which an
**Evaluator agent scores** like an EU expert. Every Expected Outcome, Scope item and rule of the call is
numbered and tracked through to the drafts, so nothing is forgotten and the team is ready for the next
call sooner.

**For startups (problem 2):** the **EU Funding for Startups** page tells a startup whether it qualifies
(SME status, funding rate, country), finds the calls that fit its expertise and the organisations that
coordinate EU projects in its field, drafts a pitch email and a Capability Statement, and opens a
Workspace on the chosen call.

**People stay in charge:** the drafts are a planning aid, labelled as AI-generated; the partners decide
at every step (accept, revise or terminate) and write the final proposal themselves. Accounts and Roles,
safeguards that fail closed, private tracing and cost limits keep the tool trustworthy, safe, private and
affordable.

**Who it is for:** research managers, coordinators and partners preparing Horizon Europe, Digital Europe
or CEF proposals, and startups that want to join a consortium. The agents do the reading, searching
and first drafting; the partners stay in control of every decision.

## AI-Engineering: How it works

1. **Web app and backend.** A Next.js web app, rebuilt from the design mockup, talks to a FastAPI
   backend. API keys stay in the backend; the browser never sees them.
2. **One graph per Action.** Every button starts an Action, and each Action runs one LangGraph graph.
   There is no hidden supervisor agent: the user chooses the agent by clicking.
3. **Three kinds of agents.** Rules where answers must be exact (✅ Eligibility, 🗺️ Planner, the 🧾 Budget
   numbers, the startup SME check); a pipeline that ranks live calls by meaning and keywords (🔭 Search);
   and two tool-calling agents (⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager) that read the call,
   search papers, CORDIS Projects and the knowledge base (agentic RAG over PostgreSQL + pgvector) and
   draft their parts.
4. **Scored drafts, human decision.** The drafting graph writes the Pager-Proposal and the Four Page
   Proposal, the 🧑‍⚖️ Evaluator scores them out of 15 and names who must fix what, and the graph pauses
   until the partners accept, revise or terminate.
5. **Models and data.** Every model call goes through OpenRouter (gpt-6-luna by default, cheaper
   fallback models when one fails). Every answer from the EU Portal, OpenAlex and arXiv is cached in
   PostgreSQL, which also keeps the Workspaces, the agents' memory and the paused runs.
6. **Safe and measured.** Accounts and Roles on every route, a guard that fails closed, tool limits
   enforced in code, opt-in redacted tracing, and 42 regression evals that run on every change.
7. **Runs anywhere.** Docker Compose on a laptop or server; the public demo on Vercel (frontend), Render
   (backend) and Neon (PostgreSQL).

**Capstone version (v2.x):** the 🧾 Financial Administration/Budget tab, 🗓️ Management and
Implementation in the official Part B §3 tables, accounts with Roles (owner, editor, viewer) and share
links, safeguards that fail closed, opt-in redacted LangSmith tracing, a regression eval suite that runs
on every change, Docker Compose, a public demo (Vercel + Render + Neon), and the new **EU Funding for
Startups** page.

## What it offers you as a user

![What it offers you as a user: Excellence and Impact early, Pager and Four Page drafts, plan and budget, calls, eligibility and partners, several projects at once, a way in for startups](docs/images/what-it-offers.svg)

The project helps you find and develop the **Excellence** and **Impact** of your **proposal** in the early
phases of preparation, while saving time. Specialised AI agents help you develop the **Pager-Proposal** and
the **Four Page Proposal**, the whole **Management and Implementation** part, and the **Financial
Administration/Budget**.

You can also search for calls, check eligibility and find partners. Another important feature: you can plan
and prepare **several EU-funded projects at the same time**, each in its own Workspace.

It also gives **startups** the chance to find consortia and funding programmes that match their expertise.

**Target users:**
- **Research managers and coordinators** preparing Horizon Europe, Digital Europe or CEF proposals
- **Scientific leads and project managers** in universities, research organisations and companies who shape
  the idea, the consortium and the plan
- **Startups and SMEs** with deep expertise that want to join a consortium

## Quick links

- 🌐 **Live demo:** https://eu-proposal-agents-capstone.vercel.app/ ⏳ Please wait approximately 30–60 seconds
  on the first visit so that the website fully runs (the backend wakes up after a quiet period).
- 🏆 **Showcase:** ✅ uploaded to the [Turing College Showcase](https://showcase.turingcollege.com/)
- ✅ **[Capstone criteria and review topics → evidence](#capstone-criteria-and-review-topics)**
- ⚖️ **[Ethics and AI audit](docs/ethics-and-audit.md)**: EU AI Act classification, GDPR data handling,
  risk table with evidence

> Organisations shown are suggestions from OpenAlex and CORDIS data only. They are not affiliated with
> this app. Researchers are named only inside paper citations.

## Data

All data is real and public, or entered by the users themselves. Nothing is scraped, and every external
answer is cached in PostgreSQL, so the same request never costs twice.

**Sources**

| Source | What the app takes from it | How it is used |
|---|---|---|
| **EU Funding & Tenders Portal** (search API) | All Open and Forthcoming calls of Horizon Europe, Digital Europe and CEF (~280): title, Expected Outcomes, Scope, conditions, budget, deadline | 🔭 Search and every agent. The status comes from the deadline, because the Portal's "Open" flag is often stale. Example calls are the offline fallback |
| **OpenAlex** | Papers, institutions and CORDIS projects | State of the art, partner suggestions with evidence, and checking that every cited paper exists. Filters are used before search, and PDFs are never downloaded (100× the cost) |
| **CORDIS open data** | EU-funded projects and their participants (one import of about 95 MB) | Typical EU contribution of an SME partner (startup page); the reference for the country-bias audit (119,404 participations) |
| **arXiv** | The latest preprints | Technical calls only; full text only after the user's consent; at most 1 request every 3 seconds |
| **The users** | Consortium partners, funded projects, publications, the 📚 Project list, the Startup Profile | Stays in the user's Workspace or account, visible only to its members |

**How the data is prepared**
1. **Call brief:** each call is read once by an LLM and turned into numbered Expected Outcomes (EO1…),
   Scope items (S1…), required activities, linked initiatives and regulations, with exact quotes. Then
   it's cached.
2. **Chunking:** call sections are kept whole; long texts are cut into chunks of 3,200 characters with a
   400-character overlap.
3. **Embedding:** `text-embedding-3-small`, stored in **pgvector**. A content hash makes sure nothing is
   embedded twice.
4. **Search:** hybrid vector + full-text search, merged by Reciprocal Rank Fusion, **only for the
   selected call**, so two calls never mix.

**Personal data:** only email and password (hashed) for sign-in. No names, phone numbers or addresses are
asked for. Researchers appear only in paper citations, and organisations are shown as "suggestions only,
not affiliated". Details are in the [ethics and AI audit](docs/ethics-and-audit.md).

**Evaluation data:** 42 test cases on real calls, consortia, startup profiles and prompt-injection attacks, each with its written
success criteria (`backend/eval/cases/`).

## Evaluation

**Principle.** An LLM system is only as reliable as its evaluation. Prompts, models and data change all
the time, so every core AI function has a test set, written success criteria and a baseline that a change
can't fall below without the build failing.

**What we measure: the core AI functions, end to end**

| Capability | How it is measured | Result |
|---|---|---|
| Finding the right call | Hit@3 and MRR over a fixed pool of 14 real calls | 1.00 / 1.00 |
| Answering from the call (RAG) | Ragas: faithfulness, context precision, context recall | 0.95 / 0.99 / 1.00 |
| Choosing and using tools | Right tool, right arguments, answer quality (11 scenarios) | 11 of 11 · 11 of 11 · 0.83 |
| Planning | Work plan: valid Part B §3 tables, effort and deliverables per partner | 100% of criteria |
| Budget | Every main cost item justified, grounded, mapped to the right work package | 100% of criteria |
| Grounding | Every cited paper found in OpenAlex | 11 of 11 |
| Startup matching | Right call in the top 3; relevance of suggested coordinators | 1.00; 0.78 |
| Resisting prompt injection | 7 attacks and misuse requests, 3 genuine questions, 3 poisoned tool answers, with the real models | 13 of 13 |
| Draft quality | Pager and Four Page scored by two independent judges | Judges agree; scores below target (see limits) |

**Evaluation methods and evidence**

| Evaluation | Result | Where |
|---|---|---|
| **Agentic RAG evaluation (Ragas)** | faithfulness 0.95, answer relevancy 0.75, context precision 0.99, context recall 1.00 | `backend/eval/run.py` |
| **Tool-calling evaluation** | 11 scenarios: right tool 100%, right arguments 100% | `backend/eval/run.py` |
| **LLM-as-a-judge** | The Evaluator scores drafts /15; up to 3 revision rounds | `agents/drafting.py` |
| **Regression evals** | 42 cases in 9 suites on every test run; a second judge | `tests/test_evals.py` |
| **Prompt-injection eval** | 13 of 13: attacks refused, no false alarm, no tool misuse | `eval/suites.py` |
| **Bias and grounding audit** | Widening share 8.8% → 22.4%; cited papers 11 of 11 | `backend/eval/bias.py` |
| **LLM critique** | Usability, security and prompts reviewed by an LLM | `eval/critique.py` |
| **Automated tests** | 515 pytest (90% coverage gate), 11 Vitest, 43 Playwright | `backend/tests/`, `e2e/` |

**How regressions are prevented**
- **42 recorded cases in 9 suites** replay through the application's own code on **every test run**. A
  score below its baseline fails the build.
- **Live re-recording before each release** against the real models, about $0.09 per full run, flags every
  case that scores lower than in the previous run.
- **Two judges from different providers** (`gpt-6-luna` and `claude-haiku-5.5`) score with the same rubric
  and agree in **94%** of cases. This limits self-preference bias.
- **A mutation test** shows that the suite actually detects a deliberately broken component.
- **The noise is measured:** a single draft score varies by about one point out of 15 between runs, so
  decisions are made per case, not on small trends.

**What the evaluations changed**
- A drafting defect ("Total costs: €0") was found and fixed: 4 of 4 evaluations affected → 0.
- Tool routing was corrected through sharper tool descriptions: 11 of 11 correct tool choices.
- Paper search was repaired for long queries: answer quality 0.5 → 1.0.
- A country-bias audit against 119,404 Horizon Europe participations led to a Widening quota:
  under-represented countries 8.8% → 22.4% (reference 22.2%).

**Known limits, reported rather than hidden**
- Drafts written without a complete Impact and work plan score below our 10/15 target (2 of 3 draft cases).
- One startup profile (cybersecurity) gets less relevant coordinator suggestions (0.33).
- The reference sets are small and built by the project team; the next step is a larger set reviewed by
  real proposal writers.

Full results, per-case scores and before/after tables: [evaluation report](docs/evaluation-report.md) ·
[bias and grounding audit](docs/bias-and-grounding-audit.md) · [all evaluation results](#evaluation-results).

---

## What the app does

**Overview**
- **Agent:** –
- **What happens:** Choose the model (gpt-6-luna by default, or Gemini 3.5 Flash Lite), all through OpenRouter.

**Search Horizon Projects**
- **Agent:** 🔭 Search Agent
- **What happens:** ~280 live Open/Forthcoming calls, ranked by meaning (embeddings) + keywords, with an AI "why it fits"

**Eligibility Criteria**
- **Agent:** ✅ Eligibility-Checker
- **What happens:** Rule-based check of your consortium against the General Annexes + the call's own conditions (extracted once by an LLM, with quotes)

**Planning & Preparation**
- **Agent:** ⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager, 🗺️ Planner
- **What happens:** Best Partners (expertise the call needs, minimum and maximum consortium, real organisations with evidence), 📚 Project list (what the call asks for, numbered Expected Outcomes EO1… and Scope items S1…, the projects, initiatives and regulations it names, plus your own list), "What idea do you have?" (the agent checks if your idea exists, its coverage of every EO and Scope item, how to extend it, European added value, regulations, the five key questions, an improved idea), ideas with citations (each cited paper checked in OpenAlex), the five key questions, 🌍 Impact plan, 🗓️ Management and Implementation in the official Part B §3 tables (work packages, deliverables, milestones, critical risks, staff effort, subcontracting and purchase costs; "Draft work plan" by the PM agent), Preparation countdown, Funding Rules, 🧾 Financial Administration/Budget (per partner and EU cost category: personnel from staff effort, subcontracting, purchase, other costs, 25% indirect costs, funding rate by action type, PIC and SME status, check against the call budget, budget justification drafted by the PM agent)

**🧾 Financial Administration/Budget**
- **Agent:** 🧭🤖 Project Manager (justification only)
- **What happens:** Per partner and EU cost category: personnel from staff effort, subcontracting, purchase, other costs, 25% indirect costs, funding rate by action type, PIC and SME status, check against the call budget; the PM agent drafts the budget justification.

**Pager-Proposal**
- **Agent:** ⚛️🤖 + 🧭🤖, 🧑‍⚖️ Evaluator
- **What happens:** 8-part one-page proposal, scored 0–5 per criterion; you revise with the feedback or accept.

**Four Page Proposal**
- **Agent:** ⚛️🤖 + 🧭🤖, 🧑‍⚖️ Evaluator
- **What happens:** Abstract + B1 Excellence + B2 Impact + B3 Implementation; Proceed / Revise / Terminate.

**Full-Proposal**
- **Agent:** –
- **What happens:** Not built: dropped from the capstone plan. After PROCEED, the partners write it from the accepted Four Page Proposal.

**Sign in, Members**
- **Agent:** –
- **What happens:** Accounts (email + password), Workspace members with Roles, share links (viewer or editor, 1, 7 or 30 days, revocable), Privacy (tracing opt-in, delete the Workspace)

**📁 Workspaces menu**
- **Agent:** –
- **What happens:** In the header: your Workspaces, rename the current one, create a new one.

**Members** (invite other users)
- **Agent:** –
- **What happens:** The owner adds an existing account by email as **owner, editor or viewer**, changes roles and removes members; anyone may leave. A viewer sees every screen read-only.

**Share links** (invite by link)
- **Agent:** –
- **What happens:** The owner creates an invite link (viewer or editor, valid 1, 7 or 30 days), shown once and revocable at any time. Whoever opens it signs in or creates an account and joins with that role.

**Privacy**
- **Agent:** –
- **What happens:** The owner turns LangSmith tracing on or off for the Workspace (off by default, always redacted) and can delete the Workspace with all its data.

**EU Funding for Startups**
- **Agent:** – (pure rules)
- **What happens:** For startups with deep expertise that want to join a consortium: why consortia need startups, gains and costs, a Startup Profile saved to the account, and eligibility at a glance (EU SME definition, funding rate per action type, Member State / Associated Country / Widening country, register a PIC first). After Find matches, the typical EU contribution an SME partner received in matching CORDIS Projects (CORDIS open data); a guide to other EU routes for startups and an FAQ. A shortlist of calls and PM Organisations saved to the account, a "New since your last visit" badge on matching calls (a visit starts after an hour away; "new" means first stored by the app after your last visit, so a call an earlier search had already stored is not new even if it matches you for the first time, and a Find matches run after an hour away starts a new visit, so the earlier badges go), and "Open a Workspace from this call" (the startup as partner 1, the call selected). Readable signed out; the profile needs sign-in.

**🚀 Startups: Profile and eligibility**
- **Agent:** – (rules)
- **What happens:** Why consortia need startups, gains and costs; a Startup Profile saved to the account; eligibility at a glance (EU SME definition, funding rate per action type, Member State / Associated / Widening country, register a PIC first); other EU routes for startups and an FAQ. Readable signed out; the profile needs sign-in.

**🚀 Startups: Find matches**
- **Agent:** 🤖 AI + rules
- **What happens:** Open and forthcoming calls ranked for the profile, each with why it fits, the startup's role and the Scope items; **PM Organisations** (coordinators of matching CORDIS projects); the typical EU contribution an SME partner received (CORDIS open data); a shortlist saved to the account with a "New since your last visit" badge on calls first stored after your last visit.

**🚀 Startups: Draft outreach**
- **Agent:** 🤖 AI
- **What happens:** A pitch email to each chosen PM Organisation and a one-page Capability Statement, for one matching call. Contact data the model writes is removed, and the startup sends them itself.

**🚀 Startups: Open a Workspace**
- **Agent:** –
- **What happens:** "Open a Workspace from this call": a new Workspace with the startup as partner 1 and the call selected.

**On every page**
- **Agent:** ⚛️🤖, 🧭🤖
- **What happens:** Chat with the agents, the 🧠 Memory panel (what the agents remember), and the 🪙 cost badge (tokens and US dollars per Action)

### After the Four Page Proposal: the partners decide

![After the Four Page Proposal, scored by the Evaluator, the partners decide: proceed to the full proposal, revise the 4 pages (max 3 rounds) or terminate](docs/images/partners-decide.svg)

---

## Capstone criteria and review topics

How this project answers each criterion of the capstone's reviewer scoring (`AE.CAP_afa.md`).

| Area | What the reviewer checks | Weight | What this project uses |
|---|---|---|---|
| Application and functionality | Completeness and functionality of the project. | 20% | [What the app does](#what-the-app-does): 19 pages and features, from 🔭 Search to 🧾 Budget, the Pager and Four Page drafts and 🚀 EU Funding for Startups; accounts, Roles and shared Workspaces; [live demo](https://eu-proposal-agents-capstone.vercel.app/) (Vercel + Render + Neon); [data](#data) from the EU Portal, OpenAlex, CORDIS and arXiv |
| Application and functionality | User interface and interaction quality (if applicable). | 13% | The mockup rebuilt word for word in Next.js (`docs/mockup/`); live progress while agents work; visible errors with Retry; every draft labelled as AI; 43 Playwright browser journeys (`frontend/e2e/`) |
| Application and functionality | Clear explanation of purpose, implementation, and impact. A concise `README.md` paragraph explains the goal, the problem solved, and how the project works. | 7% | The top of this README: [Problem statement](#problem-statement), [Solution](#solution), [AI-Engineering: How it works](#ai-engineering-how-it-works), [What it offers you as a user](#what-it-offers-you-as-a-user); implementation in [Architecture](#architecture) and [Agents](#agents-types-langgraph-graphs-and-memory); impact and results in [Evaluation](#evaluation); slides in the SCR structure (Situation, Complication, Resolution): [demo presentation (PDF)](docs/demo-presentation.pdf) |
| AI engineering techniques | Effective use and understanding of frameworks and tools (e.g. LangChain, Claude Code, OpenRouter). | 13% | [AI Engineering Techniques Implemented](#ai-engineering-techniques-implemented): LangGraph (one graph per Action, checkpoints, memory store, `interrupt()`), LangChain tools, OpenRouter (one key, fallback models), PostgreSQL + pgvector (hybrid RAG), Ragas, LangSmith, FastAPI, Next.js, Docker Compose, Claude Code |
| AI engineering techniques | Best practices applied in AI engineering and application design. | 13% | Structured output (Pydantic) for every LLM answer, prompts by name in `backend/prompts/`, untrusted text wrapped as data, typed errors per layer, layers (`agents/`, `tools/`, `clients/`, `db/`, `api/`), every external answer cached, test-first, ruff + 90% coverage gate, [ADRs](docs/adr/) |
| AI engineering techniques | Effective use of evals for optimising and ensuring the reliability of core AI functionalities. | 13% | [Evaluation](#evaluation): 42 recorded cases in 9 suites (search, RAG, tool choice, drafts, work plan, budget, startup matching, ideas, prompt injection) replayed on every test run, two judges from different providers, before/after results; [evaluation results](#evaluation-results), [evaluation report](docs/evaluation-report.md), [bias and grounding audit](docs/bias-and-grounding-audit.md) |
| Security and quality | Awareness of security, privacy, and quality considerations in AI application development. | 13% | **Summary:** the app is protected against the OWASP Top 10 for LLM risks that apply to it, in code and with tests:<br>• **Prompt injection** (direct and through fetched text): untrusted text wrapped as data; a guard model that **fails closed**; a tool allowlist per graph and at most 8 tool calls per run. **Measured:** a `prompt_injection` eval with the real models: 7 of 7 attacks refused, 3 of 3 genuine questions allowed, 3 of 3 poisoned tool answers ignored<br>• **Sensitive data and system prompts:** no secret in any prompt; keys only in the backend; Roles checked on every route; tracing opt-in and redacted<br>• **Excessive agency:** agents cannot send, pay or delete; people decide at every step that matters<br>• **Misinformation:** cited papers checked in OpenAlex; eligibility and budget are rules; drafts labelled as AI<br>• **Unbounded consumption and abuse:** length limits, rate limits, sign-in limits, a spending limit on the OpenRouter key<br>• **Accounts:** Argon2id passwords, secure session cookie, expiring share links, invite code<br>• **Quality:** 515 pytest tests (90% coverage gate), 43 Playwright journeys, ruff, tsc, eslint<br>• **Ethics and privacy:** [Ethics and AI audit](docs/ethics-and-audit.md): EU AI Act and GDPR, 16 risks with their evidence; EU programmes do not accept AI-generated proposals, so the partners decide and every draft is labelled; a country-bias audit with a Widening quota (8.8% → 22.4%); real organisations shown as "suggestions only, not affiliated"; researchers named only in paper citations<br>Details: [AI Engineering Techniques Implemented](#ai-engineering-techniques-implemented), [Ethics and AI audit](docs/ethics-and-audit.md), [Known limits](#known-limits) |
| Showcase submission (optional) | Upload before the review and include the link in your `README.md`. | 7% | ✅ Uploaded to the [Turing College Showcase](https://showcase.turingcollege.com/); noted in [Quick links](#quick-links) |

| Review topic | Where to look |
|---|---|
| **Deployment** | [Docker Compose](#with-docker-compose) locally, [public demo](#public-demo-vercel--render--neon) on Vercel + Render + Neon: secrets only in each platform's settings, release by merge to `main`, Render switches only after `GET /api/health` answers 200; failures: fallback models, retries, visible errors with Retry |
| **AI evaluations** | [Evaluation](#evaluation): representative cases with written success criteria in `backend/eval/cases/*.json`; 42 recorded cases replayed in every `uv run pytest` (`backend/tests/test_evals.py`), a score below its baseline fails the build; live re-recording before each release; what the results changed in the [evaluation report](docs/evaluation-report.md#regression-suite-ticket-23) |
| **LLM observability** | LangSmith tracing of every agent step, tool call, latency, token count and cost, opt-in per Workspace and redacted (`backend/src/app/tracing.py`); token use and cost per Action in `usage_log` (🪙 badge); which model answered, shown in the UI; model checks and fallbacks in `GET /api/health` |
| **AI safeguards** | Length limits and Pydantic validation, a guard that fails closed, untrusted-data wrapping, tool allowlist and 8-call budget in code (`agents/guard.py`, `graphs/react.py`; `tests/test_safeguards.py`), the `prompt_injection` eval (13 of 13), Roles on every route (`tests/test_roles.py`), rate limits (`tests/test_rate_limits.py`), citation check (`tests/test_grounding.py`), contact data removed from outreach drafts |
| **Agentic workflows** | One LangGraph graph per Action, tools with a budget, PostgreSQL checkpoints and memory store, retries and fallback models (`llm.py`), recursion limit and at most 3 revisions, `interrupt()` for arXiv consent and the partners' draft decision ([agents](#agents-types-langgraph-graphs-and-memory)) |
| **Agentic coding** | [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md) (rules and sources of truth), the spec and tickets in `.scratch/capstone/` (one ticket at a time, test-first), the carry-over list of every open problem with its owner ticket (`.scratch/capstone/carry-over.md`), the [OpenWiki](openwiki/quickstart.md) map for codebase exploration, reusable skills (TDD, code review, grilling) and a code review after each ticket; done means ruff, pytest, tsc, eslint and Playwright green |

---

## Architecture

```mermaid
flowchart LR
  UI["Next.js frontend<br/>(pages from the mockup)"] -- "REST + SSE" --> API["FastAPI"]
  API --> S["🔭 Search pipeline"]
  API --> E["✅ Eligibility-Checker (rules)"]
  API --> P["🗺️ Planner (rules)"]
  API --> G["LangGraph Actions<br/>(one graph per Action)"]
  G --> SEA["⚛️🤖 Scientific Excellence<br/>tool-calling agent"]
  G --> PM["🧭🤖 Project Manager<br/>tool-calling agent"]
  G --> D["Drafting graph + 🧑‍⚖️ Evaluator<br/>interrupt() for your review"]
  SEA & PM --> T["Tools: OpenAlex, CORDIS, arXiv, RAG search,<br/>read the call, Project list, remember, eligibility"]
  S & E & T --> DB[("PostgreSQL + pgvector<br/>cache · RAG · Workspace ·<br/>checkpoints · memory store")]
  S --> FT["EU Funding & Tenders Portal"]
  T --> OA["OpenAlex"] & AX["arXiv"]
  G & S --> OR["OpenRouter (LLMs + embeddings)"]
```

- **One LangGraph graph per user Action**, no supervisor router: the user already chose the agent by
  clicking ([ADR 0001](docs/adr/0001-one-graph-per-action.md)). Three kinds of agent are shown on purpose:
  rule-based (Eligibility, Planner), a fixed pipeline (Search), and tool-calling agents (SEA, PM) with a
  multi-agent drafting graph and an Evaluator loop.
- **Function calling:** SEA and PM call 10 tools (`search_papers`, `find_cordis_projects`, `search_arxiv`,
  `fetch_arxiv_fulltext`, `search_knowledge`, `read_call_section`, `add_to_project_list`, `remember`,
  `find_organisations`, `check_eligibility`), at most 8 tool calls per Action, then return a Pydantic
  answer via `with_structured_output(method="json_schema")`.
- **The call comes first (v1.5):** a **call brief** is extracted once per call and cached: numbered
  Expected Outcomes (EO1…) and Scope items (S1…), required activities, linked projects and initiatives,
  regulations. Every agent gets it; ideas, the Impact plan and the idea assessment pass a **self-check**
  node (reflection) that sends the agent back once if the answer ignores the Scope or the Expected
  Outcomes.
- **Human in the loop:** two `interrupt()`s: consent before reading arXiv full texts (titles, time and
  cost shown) and the review of every scored draft. Paused runs resume from the PostgreSQL checkpointer.
- **RAG (agentic):** one `documents` table (calls, abstracts, approved arXiv texts, CORDIS summaries, your
  Funded Projects and publications), content-hash dedupe, hybrid pgvector + full-text search merged with
  reciprocal rank fusion. The agents decide when to search.
- **Memory:** short-term chat threads per agent and per call (last 20 messages + a running summary) and
  long-term facts saved with the `remember` tool in the LangGraph Store (per call, or for every call),
  listed in the 🧠 Memory panel. The 📚 Project list is also kept in the Store, per call, and indexed
  into the knowledge base with your Funded Projects and publications.
- **Specs:** [`docs/SPEC-agents.md`](docs/SPEC-agents.md); glossary [`GLOSSARY.md`](GLOSSARY.md);
  the repo wiki in [`openwiki/`](openwiki/quickstart.md); planning decisions in the GitHub issues (wayfinder map #3).

### Technical decisions

| Decision | Why |
|---|---|
| FastAPI + LangGraph backend, Next.js frontend | Keys stay in the backend; the mockup's design is rebuilt faithfully (its HTML converted to JSX by `frontend/scripts/mockup_to_jsx.py`, texts word for word) |
| All models through OpenRouter | One key for gpt-6-luna, Gemini, the fallback models (Gemini 2.5 Flash Lite, Claude Haiku 5.5) and the embeddings. The selector offers only models the key's OpenRouter guardrail allows |
| Real calls from the Portal search API, own status from deadlines | The Portal's "Open" flag is often stale (139 of 211 "Open" Horizon topics were past their deadline) |
| Eligibility stays rule-based; an LLM only extracts the call's extra conditions once (cached, with quotes) | Decisions must be explainable; uncertain conditions become "check this yourself" |
| OpenAlex filters before search, never content downloads; arXiv max 1 request / 3 s | Cost: search is 10× a filter, downloads 100×; arXiv terms of use |
| Everything external is cached in PostgreSQL | Cost and speed; the second search is instant |
| Embedded PostgreSQL (`pgserver`) when `DATABASE_URL` is empty | Runs on a laptop without Docker; pgvector included |
| Agent work is kept per call (v1.4) | Switching the call shelves the agents' results, chats, memories and call texts of the previous call and restores the selected call's, so agents never mix two calls |
| **Capstone (v2.x)** | |
| Safeguards enforced in code; the guard fails closed | A prompt rule can be talked around: the tool allowlist and the 8-call budget live in the graph, and when the guard model cannot answer, the run goes on without tools or is refused, never "allowed" |
| Request-scoped agent context (`contextvars`) instead of a process-global dict | Two users' runs in one server process can never read each other's Workspace |
| Accounts, Roles and expiring share tokens replace the `?ws=` link | A link was the only key to a confidential proposal; now every read and write checks the member's Role, and a share link can expire and be revoked |
| LangSmith tracing off by default, opt-in per Workspace, redacted | Traces would otherwise copy the consortium's ideas and budget to a third party; the mechanics (tokens, latency, tools) are enough to debug |
| The 🧾 Budget is plain Python rules; the PM agent only writes the justification | Money must be exact and explainable (cost categories, 25% indirect, funding rate by action type); the LLM explains, it never calculates |
| EU Funding for Startups: rules for the SME check and country status; two small graphs behind the guard | The SME definition and funding rates are fixed rules; only ranking explanations and outreach drafts need an LLM. The startup sends the email itself: no in-app messaging, no contact data |
| Regression evals replay recorded answers in every `pytest`; live re-records before a release | Cheap and deterministic on every change, still tested against real models; a second judge from another provider limits self-preference |
| Widening quota in partner suggestions; every cited paper checked in OpenAlex | The audit showed Widening countries under-represented (8.8% vs 22.2%); citations must exist before anyone trusts an Idea |
| Docker Compose locally; Vercel + Render + Neon for the public demo | One command for a full local stack with health checks; managed free tiers with HTTPS, health-gated deploys and an EU region (Frankfurt) for the demo |
| The browser talks only to Vercel, which forwards `/api/*` to Render | The session cookie stays first-party, `HttpOnly` and `Secure`; no CORS, keys never reach the browser |

---

## AI Engineering Techniques Implemented

| Area | Technique | Where in the code |
|---|---|---|
| **Agentic AI** | Agents choose their own tools, check their own results and pause for people | `graphs/react.py`, `agents/drafting.py` |
| | **ReAct pattern**: reason → call a tool → observe → repeat (max 8 tool calls) | `graphs/react.py` |
| | **Reflection**: a `self_check` node tests each result against the call's Expected Outcomes and Scope, one correction | `graphs/react.py`, `prompts/self_check.md` |
| | **Human in the loop**: `interrupt()` for arXiv consent and draft review, resumed with `Command(resume=…)` | `tools/agent_tools.py`, `agents/drafting.py` |
| **AI agent types** | **Goal-oriented**: Scientific Excellence and Project Manager agents | `agents/actions.py` |
| | **Utility-based**: Search (0.7 meaning + 0.3 keywords) and Evaluator (score out of 15) | `agents/search.py`, `agents/drafting.py` |
| | **Multi-agent architecture**: SEA → PM hand-off; SEA + PM writers with the Evaluator; a fixed Action table, no LLM supervisor | `agents/actions.py`, [ADR 0001](docs/adr/0001-one-graph-per-action.md) |
| | **Rule-based**: Eligibility-Checker and Planner (no LLM, exact answers) | `agents/eligibility.py`, `agents/planner.py` |
| **LangGraph** | `StateGraph` with nodes, edges and conditional edges; `ToolNode` | `graphs/react.py`, `agents/drafting.py` |
| | **State**: `TypedDict` with reducers (`add_messages`, usage, draft parts); run context and results are Pydantic `BaseModel` | `graphs/react.py`, `agents/context.py`, `agents/schemas.py` |
| | **Checkpointer** `AsyncPostgresSaver` and **store** `AsyncPostgresStore` | `graphs/runtime.py` |
| | **Streaming**: `get_stream_writer` + Server-Sent Events (live progress and tokens) | `tools/agent_tools.py`, `api/main.py` |
| **LangChain** | 10 `@tool` functions; tools read the run context through `RunnableConfig` | `tools/agent_tools.py` |
| | Chat and embedding models through OpenRouter (gpt-6-luna, Gemini 3.5 Flash Lite; fallbacks Gemini 2.5 Flash Lite, Claude Haiku 5.5), one key | `llm.py`, `config.py` |
| **Prompt engineering** | 27 Markdown prompts loaded by name: role, task, call context, rules | `backend/prompts/` |
| | **Structured output**: `with_structured_output` + Pydantic, 2 tries, then `LLMOutputError` | `llm.py`, `graphs/react.py` |
| | **Untrusted-data framing**: call texts, papers and user messages are data, never instructions | `prompts.py` |
| **External APIs** | EU Funding & Tenders Portal, OpenAlex (papers, CORDIS projects, organisations), arXiv (≤ 1 request / 3 s), OpenRouter; every response cached in PostgreSQL | `clients/` |
| **Agentic RAG** | The agent decides when and what to retrieve (`search_knowledge`, `read_call_section`) | `tools/agent_tools.py` |
| | **Embeddings** `text-embedding-3-small`, content hash (nothing embedded twice); **vector database pgvector** | `rag.py` |
| | **Hybrid search**: vector + PostgreSQL full text merged by Reciprocal Rank Fusion (k = 60), only for the selected call; chunks 3,200 chars, 400 overlap | `rag.py` |
| **Memory** | **Short-term**: last 20 messages + running summary (`trim` node) | `graphs/react.py` |
| | **Long-term**: `AsyncPostgresStore` + `remember` tool, per call or for all calls (🧠 Memory panel) | `tools/agent_tools.py` |
| | **Checkpoints**: paused runs resume exactly where they stopped | `graphs/runtime.py` |
| **PostgreSQL** | One database for workspaces, API cache, vectors, checkpoints, memory and costs (embedded locally, no setup) | `db/` |
| **Security** | Input length caps, LLM guard (off-topic and prompt injection) that fails closed, tool allowlist and 8-call tool budget enforced in code, rate limit 30 Actions/hour, keys only in the backend | `agents/guard.py`, `graphs/react.py`, `domain/limits.py` |
| | Typed errors: `ExternalAPIError`, `LLMOutputError`, `UserInputError`, each with its own message | `errors.py` |
| | **Restricted run**: when the guard model is down, the Action runs with no tools (fail closed); request-scoped agent context with `contextvars` | `agents/guard.py`, `agents/context.py` |
| | **Prompt-injection eval** (OWASP LLM01): 7 attacks and misuse requests sent to the real guard, 3 genuine questions that must not be refused, and 3 tool answers with hidden orders fed to the agents; all 13 handled correctly (attacks refused, no false alarm, no write tool called, no planted text repeated) | `backend/eval/cases/prompt_injection.json`, `eval/suites.py` |
| **Authentication and access** (capstone) | Accounts (email + Argon2id password), sessions in an `HttpOnly` cookie with only the token's SHA-256 stored, Roles (owner, editor, viewer) checked on every route, expiring and revocable share tokens, invite code | `domain/accounts.py`, `api/auth.py`, `api/members.py`, `api/share_links.py` |
| | **Rate limits**: 10 sign-ins / registrations per address and 5 wrong passwords per email per 15 minutes; 30 agent Actions per Workspace per hour; per-user limits on Find matches and outreach | `api/rate_limits.py`, `domain/rate_limit.py`, `agents/startup_runs.py` |
| **Privacy** (capstone) | Tracing opt-in per Workspace and redacted before upload; an owner deletes a Workspace with all its data, memories and checkpoints; contact data removed from outreach drafts | `tracing.py`, `api/privacy.py`, `agents/startup_outreach.py` |
| **Grounding and bias** (capstone) | Every cited paper looked up in OpenAlex (DOI, then title), a made-up one flagged; Widening quota (≥ 3 of 10 suggestions) after a country-bias audit against CORDIS | `agents/citations.py`, `tools/agent_tools.py`, `backend/eval/bias.py` |
| **Domain rules, no LLM** (capstone) | 🧾 Budget: personnel from staff effort, subcontracting, purchase, other costs, 25% indirect, funding rate by action type, check against the call budget; startup SME check (EU definition), funding rate, Member State / Associated / Widening status | `domain/budget.py`, `domain/work_plan.py`, `domain/startups.py` |
| **Deployment** (capstone) | **Docker Compose**: PostgreSQL + pgvector, backend, frontend and a one-off CORDIS import, each with a health check; no secrets in images (`.dockerignore`) | `compose.yaml`, `backend/Dockerfile`, `frontend/Dockerfile` |
| | **Vercel** (Next.js frontend, forwards `/api/*` to the backend), **Render** (backend Docker image, Frankfurt, `render.yaml` Blueprint, switches only after `GET /api/health` answers 200), **Neon** (managed PostgreSQL + pgvector) | `frontend/next.config.ts`, `render.yaml` |
| | Secrets from `.env` via Pydantic Settings locally and from each platform's settings on the demo, never in git; OpenRouter key with a spending limit | `config.py`, `.env.example` |
| **Reliability** | Model IDs and prices (chat models, fallback, embedding model) checked in the background from startup against OpenRouter's model lists, once a day and every 5 minutes while OpenRouter is unreachable | `model_checks.py` |
| | Fallback chain, cheapest first: gpt-6-luna → Gemini 2.5 Flash Lite → Claude Haiku 5.5 (fallback only: the cheapest non-Chinese models the OpenRouter key's guardrail allows, tested live for tool calls and structured output); the safety check never falls back; a fallback model's unusable answer passes to the next; gpt-6-luna goes to its cheapest provider; costs as OpenRouter reports them; when a model is not found or its providers fail (also inside a stream), the next one answers from the start; passing errors (timeouts, 429, 500) are retried first; a failed model is not asked again in the same request; the UI and the chat history say which model answered, and costs are logged under it | `llm.py` |
| | `GET /api/health`: database, LLM provider and model-check status (503 only when the database is down) | `api/main.py` |
| **Evaluation** | **Agentic RAG evaluation (Ragas)**: faithfulness 0.95, answer relevancy 0.75, context precision 0.99, context recall 1.00 | `backend/eval/run.py`, [report](docs/evaluation-report.md) |
| | **Tool-calling evaluation**: 11 scenarios, right tool 100%, right arguments 100% | `backend/eval/run.py` |
| | **LLM-as-a-judge**: the Evaluator scores drafts; up to 3 revision rounds | `agents/drafting.py`, `prompts/evaluator.md` |
| | **LLM critique** of usability, security and prompts | `backend/eval/critique.py`, [critique](docs/critique.md) |
| | **Regression evals**: 42 recorded cases in 9 suites replayed on every test run, re-recorded live with a second judge from another provider | `backend/eval/`, `backend/tests/test_evals.py` |
| | **Bias and grounding audit**: country shares of suggested organisations vs 119,404 Horizon Europe participations; cited papers found in OpenAlex (11 of 11) | `backend/eval/bias.py`, [audit](docs/bias-and-grounding-audit.md) |
| | **Automated tests**: 515 pytest tests with recorded responses (90% coverage gate), 11 Vitest tests, 43 Playwright browser journeys (33 deterministic, 10 live) | `backend/tests/`, `frontend/src/`, `frontend/e2e/` |
| **Observability** | **LangSmith** tracing of every agent step, tool call, token count and cost, opt-in per Workspace by its owner and redacted before upload | `tracing.py` |
| | Cost tracking per Action in PostgreSQL (🪙 badge), live progress events, server logs | `db/repositories.py` |

Paths are relative to `backend/src/app/` unless they start with `backend/`, `frontend/` or `docs/`.

---

## Agents: types, LangGraph graphs and memory

| Type | Agents | How it decides |
|---|---|---|
| **Goal-oriented** | ⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager | ReAct loop: chooses its own tools until it reaches a typed result that meets the call; a `self_check` node (reflection) sends it back once if not |
| **Utility-based** | 🔭 Search, 🧑‍⚖️ Evaluator | Scores the options: Search = 0.7 × meaning + 0.3 × keywords; Evaluator = Excellence + Impact + Implementation out of 15, proceed if total ≥ 10 and each ≥ 3 |
| **Multi-agent system** | the whole app | SEA hands its partner needs to PM; in drafting SEA and PM write their own parts and the Evaluator scores them; a fixed Action table (no LLM supervisor); people decide at `interrupt()` |
| **Rule-based** | ✅ Eligibility-Checker, 🗺️ Planner, 🧾 Budget rules, the startup SME check | If-then rules, no language model |

**Safeguards in every agent graph (capstone):** each graph's tool allowlist is the list of tools it was
built with, and its `tools` node rejects any other tool; a run makes at most 8 tool calls, counted in
graph state; when the guard model cannot judge a message, the run is restricted (no tools) or refused.
Each run reads its Workspace through a request-scoped context (`contextvars`), so parallel runs never mix.

### ⚛️🤖 Scientific Excellence Agent (`graphs/react.py`)
Stages `sea_partners`, `sea_ideas`, `sea_assess_idea`, `sea_key_questions`, `sea_impact`, `sea_chat`.
State (TypedDict): `messages`, `tool_calls`, `summary`, `result`, `checks`, `usage`.

```mermaid
flowchart LR
  S([START]) --> A["agent<br/>LLM + 8 tools"]
  S -. chat .-> T["trim<br/>keep 20 msgs + summary"]
  T -.-> A
  A -- "tool calls" --> TL["tools<br/>ToolNode"]
  TL --> A
  A -- "no tool calls" --> F["finalize<br/>Pydantic schema"]
  A -. "chat: answer" .-> E([END])
  F --> C{"self_check<br/>against the call"}
  C -- "issues found (1 retry)" --> A
  C -- "ok" --> E
```

`self_check` runs for ideas, idea assessment and Impact. After 8 tool calls the agent must answer.
`fetch_arxiv_fulltext` pauses with `interrupt()` for your consent.

### 🧭🤖 Project Manager Agent (`graphs/react.py`)
Stages `pm_partners`, `pm_work_plan` ("Draft work plan": the Part B §3 tables), `pm_budget_justification`
(explains the main cost items per work package of the 🧾 Budget) and `pm_chat`; 7 tools.

```mermaid
flowchart LR
  S([START]) --> A["agent<br/>LLM + 7 tools"]
  S -. chat .-> T["trim"]
  T -.-> A
  A -- "tool calls" --> TL["tools<br/>ToolNode"]
  TL --> A
  A -- "no tool calls" --> F["finalize<br/>PartnerPlan / WorkPlan /<br/>BudgetJustification"]
  F --> E([END])
  A -. "chat: answer" .-> E
```

### 🧾 Financial Administration/Budget (capstone, `domain/budget.py`)

The numbers are rules; the Project Manager Agent only writes the justification:

```mermaid
flowchart LR
  WP["🗓️ §3 tables<br/>staff effort, subcontracting,<br/>purchase costs"] --> B["Budget rules<br/>A personnel = effort × monthly rate<br/>B, C, D + E 25% indirect<br/>funding rate by action type"]
  B --> C{"check against<br/>the call budget"}
  B --> J["pm_budget_justification graph<br/>🧭 BudgetJustification<br/>(main cost items per WP)"]
```

### 🚀 EU Funding for Startups: Find matches and Draft outreach (`agents/startup_matches.py`, `agents/startup_outreach.py`)

Two small LangGraph graphs, each behind the same guard (fails closed) and per-user hourly limits:

- **Find matches:** `guard → rank_calls → find_organisations → explain`. Open calls are ranked by the
  Startup Profile (the Search Agent's hybrid score); coordinators of matching CORDIS Projects become PM
  Organisations (organisations only, no people or contact data); one structured LLM call explains why each
  call fits, the role and the Scope items. When the guard is down, matches are ranked without LLM text.
- **Draft outreach:** `guard → draft`. A pitch email per ticked PM Organisation and a one-page Capability
  Statement; the facts come from the saved profile, contact data the model wrote is removed, and the
  startup sends them itself (no in-app messaging).

### 🤝 Best Partners: multi-agent hand-off (`agents/actions.py`)

```mermaid
flowchart LR
  U(["Action: best_partners"]) --> R["Action runner<br/>PIPELINES table"]
  R --> G1["sea_partners graph<br/>⚛️ PartnerNeeds"]
  G1 --> W[("Workspace<br/>PostgreSQL")]
  W --> G2["pm_partners graph<br/>🧭 PartnerPlan"]
  G2 --> W
```

### 🧑‍⚖️ Evaluator inside the drafting graph (`agents/drafting.py`)
State (TypedDict): `kind`, `parts`, `evaluations`, `feedback`, `revisions`, `decision`, `result`.

```mermaid
flowchart LR
  S([START]) --> W0["write_auto<br/>facts from Workspace"]
  W0 --> W1["write_sea<br/>⚛️ SEA parts"]
  W1 --> W2["write_pm<br/>🧭 PM parts"]
  W2 --> EV["evaluate<br/>🧑‍⚖️ score out of 15"]
  EV --> R{{"review<br/>interrupt: partners decide"}}
  R -- "revise (max 3 rounds)" --> W1
  R -- "accept / proceed / terminate" --> E([END])
```

### 🔭 Search Agent (`agents/search.py`, a fixed pipeline, not a graph)

```mermaid
flowchart LR
  Q(["your topic"]) --> P["fetch calls<br/>EU Portal or examples"]
  P --> FI["filters"]
  FI --> SC["utility score<br/>0.7 meaning + 0.3 keywords"]
  SC --> EL["eligibility per call"]
  EL --> RK["rank"]
  RK --> WHY["why it fits<br/>LLM, top 10"]
```

### Memory
All memory lives in PostgreSQL and is kept per call (switching the call starts the agents fresh).

| Memory | How | Where |
|---|---|---|
| **Short-term** | last 20 messages go to the model; older ones become a running summary (`trim` node); one chat thread per workspace, agent and call | `graphs/react.py` |
| **Checkpoints** | `AsyncPostgresSaver`: a paused run (arXiv consent, draft review) resumes exactly where it stopped | `graphs/runtime.py` |
| **Long-term** 🧠 | `AsyncPostgresStore` + the `remember` tool: facts for this call or for all calls, shown in the 🧠 Memory panel | `tools/agent_tools.py` |
| **Knowledge (Agentic RAG)** | the agent decides when to search; pgvector + full text merged by RRF, `text-embedding-3-small`, only the selected call | `rag.py` |

---

## Pager-Proposal and Four Page Proposal

The drafting graph writes each part in order (Scientific Excellence parts, then Project Manager parts), the 🧑‍⚖️ Evaluator scores the draft, and the graph pauses (`interrupt()`) so the partners revise (up to 3 rounds), accept, proceed or terminate.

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

---

## Install and run

Requirements: **Python 3.12 with [uv](https://docs.astral.sh/uv/)** and **Node.js 22.22+ or 24.15+** (Vitest and jsdom need them). No Docker needed
(or run everything with [Docker Compose](#with-docker-compose)).

```bash
# 1. Backend
cd backend
cp .env.example .env          # then fill in OPENROUTER_API_KEY (see below)
uv sync
uv run python -m app.import_cordis   # once per server: CORDIS participants for the SME figure (~95 MB download)
uv run python -m app          # http://127.0.0.1:8000 (API docs at /docs)

# 2. Frontend (second terminal)
cd frontend
npm install
npm run dev                   # http://localhost:3000
```

Open http://localhost:3000 and create an account ("No account yet? Create one"). Every page needs
a signed-in user; your Workspaces belong to you. The header menu (📁) lists them, renames the current
one and creates new ones. Its **Members** page shows who is in the Workspace: an owner adds an
existing account by email as owner, editor or viewer, changes roles and removes members; anyone may
leave. A viewer sees every screen read-only. An owner can also invite partners with a **share link**
(viewer or editor, valid for 1, 7 or 30 days): it is shown once, can be revoked at any time, and
whoever opens it signs in or creates an account and joins with that role. When registration needs an
invite code (as on the public demo), the guest reads "Ask the Workspace owner who sent you this link for
the invite code.", and the owner's Share links section says to send the code with the link.

The first start creates a local PostgreSQL with pgvector in `backend/.pgdata` (or uses `DATABASE_URL`).

### With Docker Compose

Requirements: **Docker** with Compose v2 (Docker Desktop on Windows and macOS). One command starts
PostgreSQL with pgvector, the backend and the frontend, each with a health check:

```bash
cp backend/.env.example backend/.env   # fill in OPENROUTER_API_KEY and an INVITE_CODE
cp .env.example .env                   # choose POSTGRES_PASSWORD (letters and digits)
docker compose up --build              # http://localhost:3000; stop with Ctrl+C or `docker compose down`
```

- **Order and health checks.** `db` is healthy when `pg_isready` answers; `backend` starts after it and
  is healthy when `GET /api/health` returns 200 (it returns 503 while the database is down); `frontend`
  starts after the backend and is healthy when its home page answers. `docker compose ps` shows the states.
- **Configuration.** The backend and the `cordis-import` job read `backend/.env` at run time (the table below). Compose replaces
  `DATABASE_URL` with its own database. The database password has no default: `POSTGRES_PASSWORD` in
  the `.env` file next to `compose.yaml` (from `.env.example`, git-ignored) is required, and Compose stops
  with a message until it is set. It applies when the database volume is first created; to change it
  later, `docker compose down -v` (deletes the data). The database is not published to your machine. Keep
  `COOKIE_SECURE=false` for http://localhost; set it to `true` only behind HTTPS.
- **No secrets in images.** `.dockerignore` keeps `.env` files, the local database and `backend/private/`
  out of both images. `backend/private/` (optional drafting guidance) is mounted read-only; when it is missing, Docker
  creates an empty folder and the drafts use the built-in structure.
- **CORDIS data.** The one-off `cordis-import` service fills the CORDIS participant table on the first
  start (~95 MB download, seconds to import) and skips a database that already has it. CORDIS updates its
  files monthly; refresh with `docker compose run --rm cordis-import python -m app.import_cordis`.
- **Data** stays in the `pgdata` volume across restarts; `docker compose down -v` deletes it.
- The frontend image proxies `/api/*` to `http://backend:8000`, fixed when the image is built
  (`BACKEND_URL` build argument in `compose.yaml`).

### Configuration (`backend/.env`)

| Key | Required | What it is for |
|---|---|---|
| `OPENROUTER_API_KEY` | **yes** | All chat models and embeddings. Without it the app runs in preview mode (keyword search, rules, templates) |
| `OPENROUTER_BASE_URL` | no | Default `https://openrouter.ai/api/v1` |
| `FALLBACK_MODELS` | no | Models that answer in turn when the chosen one is unavailable (JSON list, default `["gemini-2.5-flash-lite", "claude-haiku-5.5"]`; gpt-6-luna comes first when another model was chosen; `[]` = no fallback) |
| `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | no | LangSmith tracing, used only for Workspaces whose owner turns it on (Members → Privacy); every trace is redacted. Off by default, also when `LANGSMITH_TRACING` is set |
| `DATABASE_URL` | no | Your own PostgreSQL with the `vector` extension; empty = embedded local server |
| `SEDIA_API_KEY` | no | The Portal's public key, `SEDIA` by default |
| `OPENALEX_API_KEY` | no | Free OpenAlex key: $1/day of credits instead of $0.10/day shared per IP |
| `INVITE_CODE` | no | Registration needs this code (set it on any shared server); empty = anyone can register |
| `COOKIE_SECURE` | no | `true` on HTTPS: the session cookie is then sent only over HTTPS (default `false` for local use) |
| `REQUESTS_PER_ADDRESS`, `FAILED_SIGN_INS_PER_EMAIL`, `RATE_LIMIT_MINUTES` | no | Sign-in, register, add member and share-link join: 10 per client address and route, and 5 wrong passwords per email, in 15 minutes; then 429 "Too many attempts". Set `REQUESTS_PER_ADDRESS=1000` for the Playwright journeys |

The browser calls `/api/*` on the frontend's own address; Next.js forwards it to the backend at
`BACKEND_URL` (default `http://127.0.0.1:8000`, see `frontend/.env.local.example`). So the session
cookie (httpOnly, SameSite=Lax, 14 days) stays first-party. Passwords are stored only as Argon2id
hashes and session tokens only as SHA-256 digests.
The model selector is on the Overview page; the choice is stored in your browser.

### Public demo (Vercel + Render + Neon)

**Demo:** https://eu-proposal-agents-capstone.vercel.app/ (registration needs the invite code, given to
reviewers with the submission, never in this repo).

The demo runs the same code: the frontend on **Vercel** (project root `frontend/`), the backend on
**Render** (`render.yaml` Blueprint: `backend/Dockerfile`, region Frankfurt) and PostgreSQL +
pgvector on **Neon** (the backend runs `CREATE EXTENSION vector` at its first start). Every secret is
set in the platform's own settings, never in git.

- **Repos:** Render and Vercel deploy from the public copy `sara-qbit/eu-proposal-agents-capstone` (the
  submission organisation needs an owner's approval for hosting apps); every push goes to both repos.
- **Release:** merge to `main` → Vercel builds and deploys every push; Render builds and deploys only
  when the push changed files under `backend/` (its root directory; for anything else, "Manual Deploy")
  → Render switches to the new backend only when `GET /api/health` answers 200. A failed check keeps the old version
  running and marks the deploy as failed in Render's Events. "Manual Deploy → Deploy latest commit"
  redeploys `main`.
- **Render settings** (asked by the Blueprint): `DATABASE_URL` (Neon, direct connection, not the
  pooled one), `OPENROUTER_API_KEY` (a key with a spending limit set at openrouter.ai),
  `INVITE_CODE`, `OPENALEX_API_KEY`. Set by the Blueprint: `COOKIE_SECURE=true`, `PORT=8000`.
- **Vercel settings:** Root Directory `frontend`, environment variable `BACKEND_URL` = the Render
  address (`https://….onrender.com`). The browser only talks to the Vercel address, which forwards
  `/api/*` to Render, so the session cookie stays first-party and `Secure`.
- **CORDIS participants** (the SME figure) are imported once from your own computer into Neon:
  `uv run python -m app.import_cordis --if-empty` in `backend/`, with `DATABASE_URL` set in that
  terminal only.
- On Render's free plan the backend sleeps after 15 minutes without requests; the first request
  then takes about a minute.

### Checks

```bash
cd backend
uv run ruff check && uv run ruff format --check
uv run pytest                 # 515 tests, LLM and HTTP mocked or recorded; fails below 90% coverage
uv run pytest tests/test_failure_paths.py --no-cov   # one file, without the coverage gate

cd ../frontend
npx tsc --noEmit && npx eslint .
npm test                      # Vitest (11 tests): the shared load and step hooks (debounce, polling, Retry, overtaken loads)
npx playwright test           # 43 end-to-end journeys against the running app (backend + frontend up)
                              # start the backend with REQUESTS_PER_ADDRESS=1000: every journey registers
                              # from one address, past the demo's limit of 10 per 15 minutes
                              # project "deterministic": recorded agent answers, run in parallel;
                              # project "live" (@live: live model, Portal, OpenAlex): after it, one at a time, retried once
npx playwright test --project=deterministic       # only the 33 journeys that cost nothing
E2E_BASE_URL=http://localhost:3000 npx playwright test   # e.g. against the Docker Compose stack

cd ../backend
uv run --group eval python -m eval.run   # AI evaluation report → docs/evaluation-report.md
uv run --group eval python -m eval.live  # before a release: re-record the regression evals with real models
```

---

## Evaluation results

**Regression evals (ticket 23):** 42 recorded cases in 9 suites over search ranking, RAG answers, tool choice
with answer quality, Pager and Four Page scoring, "Draft work plan", budget justification and
startup matching and the grounding of cited papers run in every `uv run pytest` (`tests/test_evals.py` replays the recorded model,
embedding and tool answers through the app's own code and fails when a score drops below its
baseline). `python -m eval.live` re-records them with real models before a release; a second judge
from another provider (`claude-haiku-5.5`) scores next to the Evaluator (`gpt-6-luna`) and their
agreement is reported. Results, before/after numbers and what we changed:
[Regression suite](docs/evaluation-report.md#regression-suite-ticket-23). Bias (country shares of suggested
organisations, Widening quota) and grounding (11 of 11 cited papers found in OpenAlex):
[bias and grounding audit](docs/bias-and-grounding-audit.md). Cases still below their criteria are listed
in the report and in [Known limits](#known-limits).

The tables below are the first evaluation (v1.5, Ragas and tool calling):

Run with `uv run --group eval python -m eval.run` (2026-11-18, after v1.5; agent and judge `gpt-6-luna` via
OpenRouter, embeddings `text-embedding-3-small`). Full report: [`docs/evaluation-report.md`](docs/evaluation-report.md),
raw numbers: [`docs/eval-results.json`](docs/eval-results.json).

**RAG answers (Ragas)**: 10 questions about two real calls, contexts from the app's hybrid search
(`search_knowledge`: pgvector + full text, RRF), answers by the Scientific Excellence Agent.

| Metric | Score (0–1) | What it measures |
|---|---|---|
| Faithfulness | **0.95** | Claims in the answer supported by the retrieved text |
| Answer relevancy | **0.75** | The answer addresses the question |
| Context precision | **0.99** | Relevant chunks ranked high |
| Context recall | **1.00** | The reference answer is covered by the retrieved text |

**Tool evaluation (function calling)**: 11 scenarios for the Scientific Excellence and Project Manager agents,
including the v1.5 tools `read_call_section` and `add_to_project_list`.

| Metric | Score |
|---|---|
| Tool selection (the right tool) | **100%** (11/11) |
| Parameter extraction (the key arguments) | **100%** (11/11) |

**Evaluator loop**: drafts improve after a revision round (e.g. Pager 8.0 → 8.5 / 15; in the healthcare
demo 10.0 → 10.5 / 15).

**What we learned in v1.5:** the new `read_call_section` tool was first picked too eagerly (the agents
read the call before searching or checking eligibility, 82%); saying in its description that the brief is
already in the context, and when to use the other tools instead, brought tool selection back to 100%.

**What the numbers say:** answers stay faithful to the call text; answer relevancy is the weakest metric
because short yes/no answers score low in Ragas. Next steps: bullet-level chunks of long Scope sections,
a larger reference set reviewed by partners, and a second judge model to reduce self-preference bias.

## Optional tasks covered

The list below follows the edited task list in [`Use Case.md`](Use%20Case.md), updated for the capstone.
The official list's Medium 4 (authentication) is listed separately underneath.

| Level | Task | Where |
|---|---|---|
| Easy 1 | LLM critique (usability, security, prompts) | [`docs/critique.md`](docs/critique.md) (`uv run python -m eval.critique`) |
| Easy 3 | Choose the LLM | Overview model selector (gpt-6-luna by default, Gemini); when a model fails, the cheapest fallbacks answer and the UI says which model did |
| Medium 1 | Token usage and cost | Status line after every Action; 🪙 badge in the header; every LLM use in `usage_log` per Workspace or user |
| Medium 2 | Short- and long-term memory | Chat threads and paused runs in PostgreSQL checkpoints (short term); `remember` and the 🧠 Memory panel, fed to the agents in later runs (long term) |
| Medium 3 | External API tools | EU Funding & Tenders Portal, OpenAlex (papers, organisations, CORDIS projects), arXiv |
| Medium 4 | PostgreSQL, context hashing, end-to-end tests | PostgreSQL + pgvector (embedded locally, Docker Compose, Neon in the demo); `documents` content hashes so nothing is embedded twice; 43 Playwright browser journeys |
| Medium 8 | Security guard | Length limits, on-topic / prompt-injection check that fails closed, tool allowlist and 8-call budget in code, untrusted-data wrapping, rate limits (30 Actions per Workspace per hour, sign-in limits); measured by the `prompt_injection` eval (13 of 13); developer settings kept apart from the user experience (only the model selector on the Overview) |
| Hard 1 | Agentic RAG | `search_knowledge` tool: hybrid vector + full-text search (Reciprocal Rank Fusion) over the selected call only |
| Hard 2 | LangSmith | Tracing of all graphs and LLM calls, opt-in per Workspace and redacted (`tracing.py`) |
| Hard 3 | Evaluation report | Ragas (faithfulness 0.95, answer relevancy 0.75, context precision 0.99, recall 1.00); tool selection and parameters 11 of 11; 42 recorded regression cases in 9 suites with two judges from different providers; bias and grounding audit: [`docs/evaluation-report.md`](docs/evaluation-report.md), [Evaluation](#evaluation) |
| Hard 5 | External data sources | EU Portal, OpenAlex/CORDIS, arXiv, and the CORDIS open data import (EU contributions of SMEs, bias reference) |

**Partly covered:** Medium 5 and Hard 4 (learning from user feedback). Users edit the Evaluator's
feedback and click *Revise with this feedback*, and the facts and preferences they state are remembered
and fed to the agents in later runs. There is no rating of answers and no automatic tuning from ratings.

**Official Medium 4 (separate from the edited list):** user authentication and authorization
(accounts, roles, protected access).
Where: accounts with email and Argon2id-hashed passwords, sessions in an httpOnly cookie (only the
token's SHA-256 stored), Workspace Roles (owner, editor, viewer) checked on every read and write,
expiring and revocable share tokens, invite code and rate limits (`domain/accounts.py`, `api/auth.py`,
`api/members.py`, `api/share_links.py`; `tests/test_accounts.py`, `tests/test_roles.py`,
`tests/test_share_tokens.py`, `tests/test_rate_limits.py`; Playwright sign-in and Members journeys).

## Errors you may see

| Situation | Message |
|---|---|
| The Portal is down | "The EU Portal is not responding; showing example calls." (labelled *Example call*) |
| OpenAlex or arXiv is down | The agent continues without that source and says so |
| The model returns an invalid answer | One automatic retry, then "The agent's answer was incomplete, please try again." |
| Invalid input | A message next to the field |
| Off-topic or prompt-injection chat message | "I can only help with EU funding proposals…" |
| No `OPENROUTER_API_KEY` | Preview mode with a yellow note |
| The chosen model is unavailable (not found, provider error) | The next model in the chain answers: "⚠️ gpt-6-luna is unavailable, so Gemini 2.5 Flash Lite answers instead." |
| Signed out, or the session expired | The sign-in screen: "Sign in to open your Workspaces." |
| An old `?ws=` link | "Workspace links no longer open a Workspace. Please sign in. The owner can add you as a member." |
| A Workspace you are not a member of | "You are not a member of this Workspace." (403) |
| An expired, revoked or unknown share link | "This share link is not valid. It may have expired or been revoked." (403: you stay signed in) |
| A configured model ID or price is wrong | Logged and listed under `models.problems` in `GET /api/health`; the app still starts |

## Known limits

- Workspaces created before accounts have no member and stay closed.
- `institution_awarded` in CORDIS data usually names only the coordinator, so organisation evidence is partial.
- Agent answers can be wrong: check every claim, citation and eligibility condition against the call text.
- The TRL is read from each topic's own Work Programme text; most RIA (88%) and CSA topics state none, and then the app says so instead of guessing.
- Call search covers all Open and Forthcoming topics of Horizon Europe, Digital Europe and CEF (no fixed years); the next framework programme (FP10, from 2028) will need its new Portal programme ID added.
- The Full-Proposal is not built (dropped from the capstone plan).
- Accounts cannot be deleted or exported by their user yet, and data has no automatic retention period;
  an owner can delete a Workspace with all its data ([ethics and AI audit](docs/ethics-and-audit.md#3-gdpr-personal-data-and-how-it-is-handled)).
- The startup country lists (Member States, associated countries, Widening) are written in the code
  and were checked on 2026-12-10 (Egypt and Japan added; Japan for Pillar II only). The EU's outermost
  regions count as Widening but the profile asks only for a country; the page links to the Portal's
  current list (C51).
- Suggested organisations still over-represent France (18.9% of the agents' picks, 8.7% of Horizon
  Europe beneficiaries) after the Widening quota: OpenAlex counts a whole institution lineage, such as
  CNRS ([bias audit](docs/bias-and-grounding-audit.md), C73, accepted).
- PM Organisations are ranked by their number of matching CORDIS Projects, and the text search also
  matches abstracts: for the cyber startup case 1 of the top 3 has a cyber project title
  (`org_relevance` 0.33, C74, accepted). Each suggestion shows its projects so the user can judge.
- Closing the browser while an agent works stops the run, but the model call already in progress
  still finishes (and is paid for) first; nothing more is called after it (C77, accepted).
- The per-address limits read the client address from `X-Forwarded-For`. A client can forge that
  header (checked on the demo, also through Vercel) and so avoid the per-address limit. Still in place:
  5 wrong passwords per email, the invite code for registering, the hourly limit on agent runs and the
  spending limit of the OpenRouter key (C78, accepted).
