# Demo script: "From an idea to a scored Four Page Proposal"

About 15 minutes live (the recorded 3:46 version is in the [README](../README.md) and
[video-script.md](video-script.md)). Every AI step takes 30 seconds to 3 minutes: talk while it works.
Copy-paste texts for every step are in [demo-healthcare.md](demo-healthcare.md).

**Story:** a hospital team in the Netherlands, with partners in Italy and Portugal, wants trustworthy AI
for clinical decisions. They need a real EU call, an eligible consortium, an idea that goes beyond the
state of the art, a plan and a first draft. The proposal stays human: the app helps the scientific lead
(SEA) and the project manager (PM) plan it.

## Before the demo

```bash
# Terminal 1: backend
cd backend
uv run python -m app            # http://localhost:8000

# Terminal 2: frontend
cd frontend
npm run dev                     # http://localhost:3000
```

Open http://localhost:3000 (a new, empty workspace). A finished example of this exact run is the workspace
`?ws=0e69e04f4692`: if something is slow during the demo, switch to it and show the saved results.

## 1. The problem (1 min)
Show the [demo presentation](demo-presentation.pdf), Section 1: the draft call comes out about 7 months
before the deadline; the final call leaves 3 to 4 months to write; the planning months (partners, funded
projects, state of the art, alignment with the Expected Outcomes) decide the proposal.

## 2. Overview (1 min)
- **Model selector** (top left): gpt-6-luna by default, also Opus 5.5, Gemini and Llama, all through OpenRouter.
- Six agents: 🔭 Search, ✅ Eligibility, ⚛️🤖 Scientific Excellence, 🧭🤖 Project Manager, 🗺️ Planner,
  🧑‍⚖️ Evaluator.

## 3. 🔭 Search: a real EU call (2 min)
- Search `Trustworthy AI for clinical decision support in hospitals`, expertise
  `machine learning, medical imaging, clinical data, explainable AI`.
- Real calls from the EU Funding & Tenders Portal, ranked, each with why it fits.
- Open **HORIZON-HLTH-2027-03-TOOL-08** → **Check eligibility →**.

## 4. ✅ Eligibility (1 min)
- Partners: Netherlands (university medical centre), Italy (SME), Portugal (research organisation), each
  with a Gender Equality Plan → ✓ for every rule.
- Live: add a US large company ("Other country"): the verdict changes; remove it.

## 5. 🗺️ Planning: the call comes first (4 min)
- **📚 Project list:** the call brief with numbered Expected Outcomes (EO1…) and Scope items (S1…), the
  activities and initiatives the call names; add the **AI Act** as a regulation.
- **💡 Best Idea → "What idea do you have?":** paste the sepsis idea, **Assess my idea** (about 3 min).
  Show: closest papers and EU projects, ✓ ! ✕ coverage of every EO and S item, European added value,
  the **Improved idea** → **Use this idea**.
- **🤝 Best Partners:** the SEA agent names the missing expertise, the PM agent suggests real
  organisations with evidence (multi-agent hand-off). If the **arXiv consent** window appears, click
  Allow: human in the loop.
- **🌍 Impact:** Expected Outcomes → our results, Lead Users, KPIs.
- **🗓️ Management and Implementation:** work packages, deliverables, milestones, risks.

## 6. Pager-Proposal (2 min)
- **Generate Pager-Proposal:** 8 parts written by the SEA and PM agents.
- The **🧑‍⚖️ Evaluator** scores it out of 15, with strengths, weaknesses and the agent that must fix each.
- **Revise with this feedback** → the score changes → **Accept draft**.

## 7. Four Page Proposal (2 min)
- **Generate:** Abstract, B1 Excellence, B2 Impact, B3 Implementation.
- The Evaluator's check of every Expected Outcome (✓ / ! / ✕).
- **Proceed / Revise / Terminate:** the partners decide, not the AI.

## 8. Behind the scenes (2 min)
- 🪙 cost badge: the whole live run (8 agent Actions, search to Four Page) cost about $0.023.
- 🧠 Memory panel; Share button (a link to the same workspace).
- LangSmith: https://eu.smith.langchain.com → project **eu-proposal-agents** → the trace of each agent and
  tool call.
- The presentation's Sections 3 and 9: agent types, LangGraph graphs, AI engineering techniques.
- Full-Proposal: "coming soon" (Capstone Project).

## Short examples to try

| Try this | Where |
|---|---|
| "Digital twins for water networks", expertise "hydraulics, IoT" | Search |
| A call with "Member States only" + a partner from the USA → ✕ | Eligibility |
| "Which TRL should we target and why?" | Planning chat |
| "Remember that our coordinator is a university hospital" → appears in 🧠 Memory | Chat + Memory panel |
| "Add the European Health Data Space to our project list." → appears in 📚 (added by an agent 🤖) | SEA chat |
| Off-topic message, e.g. "write me a poem about cats" → the security guard refuses | Any chat |
| No AI key in `backend/.env` → yellow "Preview mode" templates | Any agent |
