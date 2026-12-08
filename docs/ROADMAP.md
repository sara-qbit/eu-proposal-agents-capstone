# Roadmap

Version plan agreed in the wayfinder map (issue #3, ticket "MVP and versions"). Each version ran end
to end with `ruff`, `pytest` and the Playwright tests green before the next one started; each was
merged to `main` by its own pull request and tagged.

| Version | Status | Contents | PR |
|---|---|---|---|
| v0.1 | ✅ done | Backend skeleton, PostgreSQL + pgvector, Workspace API, typed errors, LangSmith; Portal client + 🔭 Search; ✅ Eligibility-Checker; Next.js shell, Overview with the model selector, Search and Eligibility pages | #41 |
| v0.2 | ✅ done | OpenAlex / CORDIS / arXiv clients, RAG, ⚛️🤖 Scientific Excellence and 🧭🤖 Project Manager agents, memory; Best Partners, Best Idea, Preparation, Funding Rules (🗺️ Planner) | #42 |
| v0.3 | ✅ done | Pager-Proposal and Four Page Proposal drafting, 🧑‍⚖️ Evaluator and review step; token and cost display; security guard | #43 |
| v1.0 | ✅ done | 🌍 Impact and 🗓️ Management and Implementation tabs, Full-Proposal "coming soon", README, evaluation report, LLM critique | #44 |
| v1.1 | ✅ done | Share-link button, Impact chat, preview-mode templates for every agent without an AI key, this roadmap | #46 |
| v1.2 | ✅ done | LangSmith EU endpoint and workspace ID | #48 |
| v1.3 | ✅ done | Impact method and Evaluator checklist from optional local guidance; proposal diagrams; demo script | #50, #51 |
| v1.4 | ✅ done | Fix: agents kept the previous call. Results, chats, memories and call texts are now kept per call; paused runs stay with their call | #53 |
| v1.5 | ✅ done | The call comes first: call brief (numbered EO/S, activities, linked initiatives, regulations), `read_call_section` tool, self-check node; "What idea do you have?" assessment; 📚 Project list (Store per call, indexed into RAG, `add_to_project_list` tool) | #54 |
| v1.6 | ✅ done | The TRL comes from the call, never a default: read from the Work Programme topic's own "Technology Readiness Level" section (then conditions/EO/Scope, only a clear project target), exact quote and General Annex B scale; a call without a TRL says so and the agents do not invent one; the consortium may set its own estimate (labelled as such) | v1.6 PR |

## Capstone Project (in progress, deadline Wednesday 2026-12-09 18:00)

Requirements and reviewer scoring: `AE.CAP_afa.md`. The plan also follows the Sprint 3 review.
The Full-Proposal is dropped from scope; draft export is out of scope.

| Version | Status | Contents |
|---|---|---|
| v2.0 | ⬜ | **Safeguards.** The guard fails closed (restricted run without tools when the guard model is unavailable); tool allowlist and per-run tool budget enforced in code; `<data>` tags are not treated as a security boundary; tests for the guard-down path. Request-scoped agent context (`contextvars`) replaces the process-global `_CONTEXTS`. Pydantic validation of `PATCH /agent-data`; planner checks robust to malformed rows. Startup validation of OpenRouter model IDs and prices, fallback model, `/health` |
| v2.1 | ⬜ | **Authentication.** User accounts (email + password), per-workspace roles (owner, editor, viewer), hashed, scoped, expiring and revocable share tokens replace the `?ws=` link, authorization on every read and write. Login and members UI |
| v2.2 | ⬜ | **Privacy and observability.** LangSmith tracing opt-in per workspace, with proposal and consortium fields redacted |
| v2.3 | ⬜ | **Frontend quality.** Visible error state, toasts and retry instead of silent `.catch(() => {})` (autosave, planner, drafts); `planning/page.tsx` split into hooks and components; `@ts-nocheck` removed from the six views through shared view props |
| v2.4 | ⬜ | **🧾 Financial Administration/Budget.** Budget per partner and EU cost category, with funding rate and indirect costs |
| v2.5 | ⬜ | **Evals.** Regression suite that runs on every change, second judge model, answer-quality metric for tool scenarios; tests for LLMOutputError/retry exhaustion, ExternalAPIError, Evaluator terminate/revise, resume after interrupt; coverage gate |
| v2.6 | ⬜ | **Deployment.** Docker Compose, and a public demo protected by the login |
| v2.7 | ⬜ | **Documentation.** `docs/ethics-and-audit.md` (EU AI Act, GDPR, risk table with evidence); README in sync (goal paragraph, capstone mapping, test counts, official Medium 4 authentication task separate from the edited task list, showcase link); `docs/SPEC-agents.md` in sync |

Agreed cut order (the user decides when to apply it): EU Funding for Startups extensions, then `@ts-nocheck` typing, bias test, coverage threshold, smaller Budget. Never cut: startup core, Management and Implementation, safeguards, accounts, evals, deployment. If time looks too short, ask the user early whether to extend the deadline or to cut.
