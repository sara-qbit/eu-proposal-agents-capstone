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

## Capstone Project (next)

- 🧾 Financial Administration/Budget (full budget tool) and the Full-Proposal.
- User accounts and a shared consortium workspace with roles (replaces share-by-link).
- Export of drafts (Word/PDF) and of the meeting agenda.
- A larger, partner-reviewed evaluation set and a second judge model.
