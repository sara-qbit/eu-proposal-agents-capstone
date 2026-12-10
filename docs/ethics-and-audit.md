# Ethics and AI audit

What the app does with AI and personal data, how it is classified under the EU AI Act, how it
handles data under the GDPR, and a risk table where every mitigation links to its code, test,
trace or eval. Checked against the code on 2026-12-10 (ticket 27).

This is the project team's own assessment for the capstone review, not legal advice.

## 1. What the AI does, and what it does not

- The agents **suggest**: calls, partner organisations, ideas, a work plan, a budget justification
  and two proposal drafts (Pager-Proposal, Four Page Proposal). The 🧑‍⚖️ Evaluator scores the drafts.
- **People decide.** Nothing is submitted to the EU Portal. The partners accept, revise or stop
  every draft (Proceed / Revise / Terminate), and every draft carries the label
  "⚠️ AI-generated draft, check before submitting".
- The ✅ Eligibility-Checker is **rule-based** (General Annexes + the call's own conditions); the
  LLM only extracts the call's conditions once, with quotes, and the user sees them.
- The app does not evaluate people. Organisations are suggested from public OpenAlex and CORDIS
  data with a "suggestions only, not affiliated" disclaimer; researchers are named only inside
  paper citations.

## 2. EU AI Act classification

| Question | Answer |
|---|---|
| Is it an AI system? | Yes: LLM agents that generate text and recommendations (Art. 3(1)). |
| Our role | **Deployer** and provider of the app; the general-purpose models (OpenAI, Google, Anthropic through OpenRouter) carry the GPAI provider duties (Art. 53). |
| Prohibited practice (Art. 5)? | No: no manipulation, social scoring, biometrics or profiling of people. |
| High-risk (Annex III)? | **No.** It does not decide access to education, employment, credit or public benefits, and it does not evaluate natural persons. Annex III 5(a) covers public authorities assessing benefits; here applicants prepare their own proposal and the EU's evaluation stays with human experts. |
| Transparency (Art. 50, from 2 August 2026) | **Applies, met:** users know they work with AI agents (agent names and robots on every page), and every generated draft is labelled as AI-generated. |
| AI literacy (Art. 4) | Help texts, the "check every claim" Known limit and the citation check explain what the AI can get wrong. |

**Result: limited-risk (transparency obligations only).** If the app were used by a funding body
to score or rank applications, it would need a new assessment.

## 3. GDPR: personal data and how it is handled

| Data | Why | Where | How it is protected |
|---|---|---|---|
| Email and password | Sign-in | `users` table | Password stored only as an Argon2 hash (`domain/accounts.py`); registration needs an invite code |
| Session | Stay signed in | `sessions` table, cookie | Only the token's hash is stored; cookie `HttpOnly`, `SameSite`, `Secure` on the demo (`COOKIE_SECURE=true`) |
| Workspace content (idea, consortium, drafts, budget) | The app's purpose | PostgreSQL | Visible only to members by Role; share links expire and can be revoked |
| Startup Profile | Find matches | `startup_profiles` | Visible only to its owner; deleted with the account row (`ON DELETE CASCADE`) |
| Client address (IP) | Rate limits | Memory only | Never written to the database; forgotten after the 15-minute window |
| Token use and cost | Cost display, limits | `usage_log` | Model, tokens and cost only, no prompt text |
| Researchers' names | Paper citations | Agent answers | Public bibliographic data (OpenAlex, arXiv), shown only as citations |

- **Data minimisation:** no names, phone numbers or addresses are asked for. Outreach drafts and
  matches remove contact data the model wrote (`agents/startup_outreach.py`,
  `agents/startup_matches.py`; `test_no_contact_details_reach_the_drafts`).
- **Processors:** prompts with Workspace text go to the chosen model through OpenRouter. The demo
  runs on Vercel, Render (Frankfurt) and Neon. Keys stay in the backend and in each platform's
  settings, never in git.
- **Tracing:** LangSmith is **off by default**. A Workspace owner can turn it on, and every trace is
  redacted first: texts, numbers and flags become `REDACTED`, only the mechanics stay
  (`tracing.py`; `tests/test_privacy.py`).
- **Erasure:** an owner deletes a Workspace with all its data, LangGraph memories and checkpoints
  included (`DELETE /api/workspaces/{id}`, `api/privacy.py`;
  `test_an_owner_deletes_a_workspace_and_all_its_data`).
- **Gaps (known limits):** there is no self-service account deletion or data export yet, and no
  automatic retention period; on the demo, these requests are handled by hand by the project team.

## 4. Risk table

| # | Risk | Mitigation | Evidence |
|---|---|---|---|
| R1 | The agent invents a paper or a citation | Every cited paper is looked up in OpenAlex by DOI or title; a made-up one is flagged "not found" next to the idea | `tools/agent_tools.py`; `tests/test_grounding.py` (`test_a_made_up_citation_is_flagged`); eval `ideas`: 11 of 11 citations found ([audit](bias-and-grounding-audit.md#2-grounding-every-cited-paper-exists)) |
| R2 | Answers not supported by the call text | Agentic RAG over the call and its documents (pgvector + full text); answers cite their source | Ragas faithfulness 0.95, context recall 1.00 ([evaluation report](evaluation-report.md)) |
| R3 | Wrong eligibility verdict | Rule-based checker; the LLM only extracts the call's conditions, with quotes the user can check | `agents/eligibility.py`; `tests/test_eligibility.py` |
| R4 | Country bias in suggested organisations (Widening countries under-represented) | Widening quota: at least 3 of 10 suggestions from Widening countries when the evidence has them; Widening share 8.8% → 22.4% (reference 22.2%) | `with_widening_quota` in `tools/agent_tools.py`; `tests/test_bias.py`; `eval/bias.py`, `eval/recorded/bias/audit.json` ([audit](bias-and-grounding-audit.md)) |
| R5 | **Remaining skew (C73, accepted):** France stays over-represented (18.9% of the agents' picks vs 8.7% of Horizon Europe beneficiaries), Germany under (5.5% vs 11.8%); distance 0.31 | Documented, no further cap: OpenAlex counts a whole institution lineage (e.g. CNRS), so national networks with many institutes collect large counts. The "suggestions only" disclaimer and the user's own partner choice stay | `eval/recorded/bias/agents.json`; `tests/test_bias.py` (`test_the_recorded_agents_audit_matches_its_report`) |
| R6 | **Off-topic PM Organisations (C74, accepted):** for the cyber startup case, 1 of the top 3 has a project with a cyber keyword in its title (`org_relevance` 0.33) | Documented as a known limit: organisations are ranked by matching CORDIS Projects, and OpenAlex's text search also matches abstracts. Each suggestion shows its projects, so the user can judge | `eval/recorded/startup_matching/`; [evaluation report](evaluation-report.md) |
| R7 | Prompt injection through chat or fetched text | Guard model checks free text and **fails closed**; fetched text is wrapped as untrusted data; a tool allowlist and a budget of 8 tool calls are enforced in the graph | `agents/guard.py`, `prompts.py`, `graphs/react.py`; `tests/test_safeguards.py` |
| R8 | Wrong tool chosen by an agent | Tool descriptions tuned with evals: when two CORDIS questions went to the knowledge base instead of `find_cordis_projects` (C75), both descriptions were sharpened; tool selection back to 11 of 11 | `tools/agent_tools.py`; eval `tool_choice` (`tests/test_evals.py`, [report](evaluation-report.md#what-the-evals-found-and-what-we-changed)) |
| R9 | Self-preference of the Evaluator | A second judge from another provider (`claude-haiku-5.5`) scores next to `gpt-6-luna`, and their agreement is reported | `eval/suites.py`; [regression suite](evaluation-report.md#regression-suite-ticket-23) |
| R10 | Over-reliance on drafts | "⚠️ AI-generated draft, check before submitting" on every draft; the partners decide (Proceed / Revise / Terminate) | `frontend/src/views/PagerView.tsx`, `FourView.tsx`; Playwright `e2e/v32.spec.ts`, `v36.spec.ts` |
| R11 | Personal data in traces | Tracing off by default, opt-in per Workspace, always redacted | `tracing.py`; `tests/test_privacy.py` |
| R12 | Account takeover, brute force, spam sign-ups | Argon2 hashes, invite code, 10 sign-ins / registrations per address per 15 minutes, 5 wrong passwords per email | `domain/accounts.py`, `api/auth.py`; `tests/test_accounts.py`, `tests/test_rate_limits.py` |
| R13 | Forged `X-Forwarded-For` avoids the per-address limit (C78, accepted) | The per-email limit, the invite code, 30 agent Actions per hour and the OpenRouter key's spending limit still hold | README Known limits |
| R14 | Runaway cost | 30 Actions per Workspace per hour, per-user limits on Find matches and outreach, cost shown after every Action, cheapest fallback models | `config.py` (`actions_per_hour`), `agents/startup_runs.py`, `llm.py`; `tests/test_startup_outreach.py` |
| R15 | Access to another consortium's Workspace | Roles (owner, editor, viewer) checked on every route; share links expire and can be revoked | `api/auth.py`, `api/share_links.py`; `tests/test_roles.py`, `tests/test_share_tokens.py` |
| R16 | Real organisations shown as if they endorsed the app | "Suggestions only, not affiliated" disclaimer on every page with organisations | README; `api/startups.py`, frontend views |

## 5. How to check it again

```bash
cd backend
uv run pytest tests/test_privacy.py tests/test_safeguards.py tests/test_grounding.py tests/test_bias.py tests/test_rate_limits.py --no-cov
uv run --group eval python -m eval.live tool_choice   # costs a few cents of OpenRouter credit
```
