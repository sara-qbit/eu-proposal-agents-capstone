# Spec: Capstone – complete, secure and ship the consortium app, and add EU Funding for Startups

**Status:** ready-for-agent (local until the project is finished; then published to GitHub Issues)

## Problem Statement

A consortium preparing an EU funding proposal can already use EU Proposal Funding Agents Supporters (v1.6.3) to search a real call, check eligibility, build the consortium and idea, plan the project and generate a Pager-Proposal and a Four Page Proposal. For the capstone, four problems remain:

1. **The proposal is not complete.** The 🧾 Financial Administration/Budget tab says "coming soon", and the budget that exists is a three-field table hidden under Funding Rules. 🗓️ Management and Implementation does not follow the structure evaluators read in the official Horizon Europe application form (Part B, section 3), so the consortium still has to rebuild its work plan by hand.
2. **The app is not safe to share or put online.** Anyone holding a `?ws=` link can read and change a Workspace. When the guard model is unavailable the guard fails open. Agent context is kept in a process-wide dictionary that never empties. Writes to agent data accept arbitrary JSON. One wrong model ID breaks every agent. Every LangSmith trace sends proposal and consortium content to a third party.
3. **Failures are silent and the evidence is thin.** Frontend autosave and planner calls swallow errors, so a user can lose a proposal edit without being told. There are no tests for guard-down behaviour, retry exhaustion, external API errors or resume after an interrupt, and there is no regression evaluation that runs on every change. The documentation no longer matches the code.
4. **Startups are left out.** Many startups have exactly the expertise EU projects need, but do not know they can join a consortium. They do not know which calls fit them or which organisations manage EU projects in their field and could take them on as a partner.

The capstone must also meet `AE.CAP_afa.md`: completeness, UI quality, a clear README, effective use of frameworks, best practices, evals for the core AI functionality, security and privacy awareness, a showcase entry, and answers in the review on deployment, AI evaluations, LLM observability, AI safeguards, agentic workflows and agentic coding techniques. The deadline is **Thursday 2026-12-10 at 18:00**.

## Solution

The app keeps its consortium app and gains a new page, **EU Funding for Startups**.

**The consortium app** is the existing app, completed and hardened:

- **🗓️ Management and Implementation** is reshaped into the official Horizon Europe Part B §3 tables: list of work packages, work package descriptions, deliverables, milestones, critical risks, staff effort, subcontracting and purchase costs, plus the consortium's capacity. The Project Manager agent drafts them, the user edits them, and the Planner checks them.
- **🧾 Financial Administration/Budget** is a real budget tool. Each partner has cost categories that follow the Horizon Europe grant model: personnel from staff effort, subcontracting, purchase costs, other costs, and 25% flat-rate indirect costs. Funding rates follow the action type. The tool also holds administrative data such as the PIC, legal status and SME status, a check against the call's budget, and a budget justification drafted by the Project Manager agent. Personnel, subcontracting and purchase costs are taken from the Management and Implementation tables, so the two always agree.
- **Accounts and roles.** Users sign in with email and password. Each Workspace has members with roles: owner, editor and viewer. Share links become scoped, expiring and revocable share tokens. Every read and write is authorized.
- **Safeguards.** The guard fails closed. Tool allowlists and per-run tool budgets are enforced in code. Agent context is request-scoped. Agent-data writes are validated. Configured models are checked at startup, with a fallback model and a health endpoint.
- **Privacy.** LangSmith tracing is opt-in per Workspace, and proposal and consortium fields are redacted before upload.
- **Visible failures.** Every failed save or agent call shows an error with a retry, and nothing is lost silently.
- **Deployment.** The app runs with one Docker Compose command, and as a public demo behind the login.

**EU Funding for Startups** is a page built for startups with deep expertise in a specialised domain. It opens with an overview that speaks to them directly: *"Are you a startup with deep expertise and skills in a specialised domain, and would you like to be part of a consortium in an EU-funded project?"* It then takes them from "I didn't know this was possible" to "I know which calls fit me, which organisations to contact, and what to send them":

1. **Overview.** Why startups are wanted in EU consortia, what they gain (funding up to 100% of costs in research actions, international partners, credibility, first customers among Lead Users), what it costs them (time, reporting), and the three steps on the page.
2. **Startup Profile.** A short guided form: expertise and domain, country, team size, founding year, technology readiness, the roles the startup could take (technology provider, pilot or demonstration site, data provider, exploitation or market partner), past grants, and available time.
3. **Eligibility at a glance.** Whether the startup meets the EU SME definition, which funding rate applies to it, whether its country is a Member State, an Associated Country or a Widening country, and what to do first (register a PIC).
4. **Best matching calls.** Open calls ranked by fit, each with why it fits, the role the startup could play, the Scope items its expertise answers, the deadline countdown, and the typical EU contribution an SME partner received in similar CORDIS Projects.
5. **PM Organisations.** Real organisations that coordinate or manage EU projects in this field, found from CORDIS Projects, with the evidence (which matching projects they coordinated, and how recently) and their public CORDIS or website link.
6. **Get ready to reach out.** A pitch email and a one-page Capability Statement drafted from the profile, which the startup copies and sends itself, plus a checklist of what PM Organisations ask partners for.
7. **Other EU routes for startups.** A short guide to routes built for startups (the EIC Accelerator and Pathfinder, cascade funding open calls from EU projects, EIT communities, European Digital Innovation Hubs), so the startup sees every door, not only consortia.

Every organisation carries the "suggestions only, not affiliated" disclaimer. The startup contacts organisations outside the app: the page is discovery only, with no in-app messaging. A startup that finds a call it wants to lead can open a Workspace in the consortium app with one click.

Evals, documentation, ethics and the audit evidence make all of this explainable in the review.

## User Stories

### Consortium app: Management and Implementation (Part B §3)

1. As a coordinator, I want a list of work packages with number, title, lead partner, person-months, start month and end month, so that my work plan matches table 3.1a of the application form.
2. As a coordinator, I want a description for each work package with objectives, tasks and the role of each partner, so that I can paste it into table 3.1b.
3. As a coordinator, I want a deliverables table with number (D1.1), name, work package, lead partner, type, dissemination level and due month, so that it matches table 3.1c.
4. As a coordinator, I want a milestones table with number, name, related work packages, due month and means of verification, so that it matches table 3.1d.
5. As a coordinator, I want a critical risks table with description, likelihood, severity, related work packages and mitigation, so that it matches table 3.1e.
6. As a coordinator, I want a staff effort table with person-months per partner per work package and totals, so that it matches table 3.1f and feeds the personnel budget.
7. As a coordinator, I want a subcontracting table per partner (task, cost, justification), so that it matches table 3.1g and feeds the budget.
8. As a coordinator, I want a purchase costs table per partner (travel and subsistence, equipment, other goods, works and services) that is flagged when it is required by the form, so that it matches table 3.1h and feeds the budget.
9. As a coordinator, I want a consortium capacity section saying why each partner is needed and how the partners complement each other, so that section 3.2 is covered.
10. As a coordinator, I want to keep the Gantt chart and the project duration, so that I still see the timeline at a glance.
11. As a coordinator, I want the 🧭🤖 Project Manager agent to draft all §3 tables from the Call brief, the idea, the consortium and the duration, so that I start from a complete first version.
12. As a coordinator, I want to edit every row the agent drafted and have my edits saved automatically, so that the consortium stays in control.
13. As a coordinator, I want Planner checks that flag a work package without a deliverable, months outside the duration, a partner with no effort, a work package lead without effort in their own work package, missing risk mitigations and deliverables with no work package, so that I fix inconsistencies before evaluators see them.
14. As a coordinator, I want the checks to tolerate rows that are incomplete or malformed and report them, instead of crashing, so that a half-filled table never breaks the page.
15. As a coordinator, I want B3 Implementation in the Four Page Proposal and the Pager-Proposal costs part to be drafted from the reshaped §3 tables, so that the drafts and the plan agree.
16. As an Evaluator agent user, I want the Evaluator to score B3 Implementation against the reshaped tables, so that its feedback refers to the real work plan.

### Consortium app: Financial Administration/Budget

17. As a coordinator, I want the 🧾 Financial Administration/Budget tab to be a working tool, not "coming soon", so that the proposal's budget is prepared in the app.
18. As a partner's financial contact, I want personnel costs calculated from my staff effort (person-months) and a monthly personnel rate I enter, so that the budget matches the work plan.
19. As a partner's financial contact, I want subcontracting and purchase costs to be taken from the §3 tables, so that I enter each figure only once.
20. As a partner's financial contact, I want an "other costs" category, so that I can include costs that fit no other category.
21. As a coordinator, I want indirect costs calculated at the 25% flat rate on eligible direct costs, excluding subcontracting, so that the budget follows the funding rules.
22. As a coordinator, I want each partner's funding rate set from the action type and the partner's legal status (100% for RIA and CSA; for IA, 70% for-profit and 100% non-profit; the Digital Europe and CEF rules from the funding rules), so that the requested EU contribution is right.
23. As a coordinator, I want per-partner totals and consortium totals for total costs, requested EU contribution and own contribution, so that I see the financial picture at once.
24. As a coordinator, I want a check against the call's budget per project, so that I see at once whether the request fits or is above the call's range.
25. As a coordinator, I want a warning when personnel costs and staff effort disagree, or when one partner's share is very unbalanced, so that evaluators do not mark the budget down.
26. As a partner's financial contact, I want to record administrative data (PIC number, legal entity type, SME status, non-profit status, country), so that the coordinator can check registration before the deadline.
27. As a coordinator, I want the Project Manager agent to draft a budget justification that explains the main cost items per work package, so that the "resources" part of the proposal is written for me.
28. As a coordinator, I want a closed H2020 call to show "no budget planning" exactly as today, so that learning-only calls stay read-only.
29. As a coordinator, I want the budget planner to move from Funding Rules into the Financial Administration/Budget tab, while Funding Rules keeps the rates and rules, so that each tab has one job.

### EU Funding for Startups

Core (ships):

30. As a startup founder, I want an "EU Funding for Startups" entry on the landing and Overview pages, so that I find the page built for me.
31. As a startup founder, I want the page to open with an overview asking whether I am a startup with deep expertise in a specialised domain that would like to join an EU-funded consortium, so that I recognise myself at once.
32. As a startup founder, I want the overview to explain why consortia need startups, what I gain (funding rate, partners, credibility, first users) and what it costs me (time, reporting), so that I can decide whether it is worth it.
33. As a startup founder, I want a guided Startup Profile form (expertise and domain, country, team size, founding year, technology readiness, possible roles, past grants, available time), so that the app can find the best match.
34. As a startup founder, I want to choose the roles I could take (technology provider, pilot or demonstration site, data provider, exploitation or market partner), so that matches reflect how I would really contribute.
35. As a startup founder, I want an eligibility-at-a-glance box (EU SME definition, my funding rate, Member State, Associated Country or Widening country), so that I know my status before I contact anyone.
36. As a startup founder from a Widening country, I want to be told that consortia actively look for partners like me, so that I see my advantage.
37. As a startup founder, I want open calls ranked by fit to my profile, each with why it fits, the role I could play and the Scope items my expertise answers, so that I know where I am wanted.
38. As a startup founder, I want each matching call to show its deadline countdown and budget per project, so that I know how much time is left and how big it is.
39. As a startup founder, I want closed calls hidden from my matches, so that I only see calls I can still join.
40. As a startup founder, I want PM Organisations that coordinate or manage EU projects in my field, ranked with the evidence (the matching CORDIS Projects they coordinated and how recently), so that I know who prepares proposals I could join.
41. As a startup founder, I want each PM Organisation's public CORDIS or website link, so that I can contact it myself.
42. As a startup founder, I want a "suggestions only, not affiliated" disclaimer on every organisation, so that I know the app does not represent them.
43. As a startup founder, I want my Startup Profile and my latest matches saved to my account, so that I can come back without typing everything again.
44. As a privacy-conscious user, I want the page to show no personal contact details of researchers or staff, so that no personal data is scraped or exposed.

Extensions (make it ready for real users and commercial use; first in the agreed cut order):

45. As a startup founder, I want a pitch email drafted for each PM Organisation from my profile and the matching call, so that my first message is specific and convincing.
46. As a startup founder, I want a one-page Capability Statement drafted from my profile, which I can copy and send, so that PM Organisations can judge my fit quickly.
47. As a startup founder, I want a "what PM Organisations will ask you" checklist (PIC, legal and financial data, team CVs, time commitment, references), so that I am ready when they reply.
48. As a startup founder, I want to see the typical EU contribution an SME partner received in similar CORDIS Projects, so that I know what participation could be worth.
49. As a startup founder, I want a short guide to other EU routes for startups (EIC Accelerator and Pathfinder, cascade funding open calls, EIT communities, European Digital Innovation Hubs), so that I see every door, not only consortia.
50. As a startup founder, I want an FAQ on what startups worry about (who owns the IP, the Consortium Agreement, when payments arrive, how much reporting there is), so that my doubts do not stop me.
51. As a startup founder, I want to save calls and PM Organisations to a shortlist, so that I can follow up later.
52. As a returning startup founder, I want a "new since your last visit" badge on matching calls, so that I notice new opportunities.
53. As a startup founder who wants to lead a proposal, I want to open a Workspace in the consortium app from a matching call with my startup as the first partner, so that I can move from discovery to preparation in one click.

### Accounts, roles and sharing

54. As a new user, I want to create an account with email and password, so that my Workspaces and startup profile belong to me.
55. As a demo operator, I want registration to require an invite code set in the configuration, so that strangers cannot spend the OpenRouter credit.
56. As a user, I want to sign in and out, with my session kept in a secure cookie, so that I stay signed in without exposing tokens to scripts.
57. As a Workspace owner, I want to give members a role (owner, editor or viewer), so that partners can view or edit as I decide.
58. As a viewer, I want to read the Workspace without being able to change it or run agent Actions, so that I can follow the proposal safely.
59. As a Workspace owner, I want to create a share link with a role and an expiry date, so that I can invite a partner without giving permanent access.
60. As a Workspace owner, I want to see and revoke my share links, so that a leaked link stops working at once.
61. As a user opening a share link, I want to join the Workspace with the role the link grants, so that joining takes one click.
62. As a user, I want every read and write of a Workspace I am not a member of to be refused with a clear message, so that my proposal stays private.
63. As an existing Sprint 3 user, I want old `?ws=` links to stop granting access and to tell me to sign in, so that the old bearer links are no longer a security hole.

### Safeguards

64. As a user, I want a free-text message to be refused or handled in a restricted, tool-less mode when the guard model is unavailable, so that prompt-injection checking never silently switches off.
65. As an operator, I want each agent to use only the tools on its allowlist, enforced in code, so that an injected instruction cannot make an agent call a tool it does not own.
66. As an operator, I want each agent run limited to its tool budget (8 tool calls) in code, so that a looping or hijacked agent stops.
67. As an operator, I want text fetched from papers, calls and the Portal treated as untrusted data while the security boundary is the allowlist and budget, so that the app does not rely on prompt tags for security.
68. As a user, I want input length caps on every free-text field, so that oversized inputs are refused with a clear message.
69. As an operator, I want agent context to belong to one request and be cleaned up after each run, so that state never leaks between runs and memory does not grow without limit.
70. As a user, I want writes to agent data to be validated against a schema for each key, so that malformed data is refused with a clear message instead of breaking the planner.
71. As an operator, I want configured model IDs and prices checked at startup against OpenRouter, so that a wrong ID is reported at once.
72. As a user, I want agents to fall back to a working model when the chosen model is unavailable, with a notice saying which model answered, so that one bad model does not break every agent.
73. As an operator, I want a health endpoint that reports the database, the LLM provider and the configured models, so that deployment checks and monitoring can see problems.

### Privacy and observability

74. As a Workspace owner, I want LangSmith tracing to be off by default and switched on per Workspace, so that my proposal content goes to a third party only when I agree.
75. As a Workspace owner, I want proposal text and consortium fields redacted in traces even when tracing is on, so that traces show the agent mechanics without our confidential content.
76. As a developer, I want traces to still show model, latency, token counts, cost and tool calls, so that I can diagnose problems without seeing the content.

### Frontend reliability and quality

77. As a user, I want a visible error message with a "Retry" button when autosave fails, so that I never lose an edit without knowing.
78. As a user, I want a visible error with a retry when a planner or agent call fails, so that I know what happened and can try again.
79. As a user, I want each typed error (external service down, invalid input, unusable model output) shown with its own message, so that I know whether to wait, fix my input or retry.
80. As a maintainer, I want the planning page split into smaller hooks and components, so that each tab can be changed safely.
81. As a maintainer, I want the six generated views type-checked through shared view props instead of `@ts-nocheck`, so that type errors are caught before release.

### Evals and tests

82. As a developer, I want a small regression eval suite that runs on every change, so that a prompt or model change cannot silently break cases that passed before.
83. As a developer, I want a second judge model scoring drafts next to the Evaluator, so that self-preference bias is measured and reduced.
84. As a developer, I want an explicit answer-quality metric for the tool-calling scenarios, so that tool evals check the answer as well as the tool choice.
85. As a developer, I want evals for the Budget justification and the EU Funding for Startups call and PM Organisation matching on small labelled sets, so that the new AI features have evidence too.
86. As a developer, I want tests for guard-down behaviour, LLM output errors after the last retry, external API errors reaching the user, Evaluator terminate and revise edge cases, and resume after an interrupt, so that the failure paths are proven.
87. As a developer, I want a coverage gate in the test run, so that coverage cannot drop unnoticed.

### Deployment

88. As a reviewer, I want to start the whole app (backend, frontend, PostgreSQL with pgvector) with one Docker Compose command, so that I can run it without installing Python or Node.
89. As a reviewer, I want a public demo URL protected by the login, so that I can try the app without installing anything.
90. As an operator, I want secrets set as environment variables on the hosting platform and never in the image or the repo, so that keys stay private.
91. As an operator, I want a documented release path (merge to main, automatic deploy, health check), and the app to show typed errors instead of crashing when an outside service fails, so that I can explain releases and failure handling.

### Documentation and presentation

92. As a reviewer, I want a concise README paragraph on the goal, the problem solved and how it works, plus a mapping to the capstone criteria and review topics, so that I find the evidence quickly.
93. As a reviewer, I want README test counts, journeys and the agent spec to match the code, so that the documentation can be trusted.
94. As a reviewer, I want the official Medium 4 authentication task listed separately from the edited task list, so that the bonus claim is unambiguous.
95. As a reviewer, I want an ethics and AI audit document (EU AI Act classification, GDPR data handling, and a risk table where every mitigation links to its code, test, trace or eval), so that security, privacy and quality awareness is evidenced.
96. As a reviewer, I want the showcase link near the top of the README, so that the optional showcase criterion is met.
84. As the presenter, I want a 20–25 minute story that follows one proposal from call search to scored draft, plus the startup path, leaving time for questions, so that the review covers the security reasoning and the agent-loop mechanics.

## Implementation Decisions

**Architecture (unchanged principles)**
- ADR 0001 stays: one LangGraph graph per Action, no supervisor router. The new Actions (draft the §3 tables, draft the budget justification, find startup matches) are each their own graph built from agent modules.
- Every LLM response is a Pydantic model through structured output. Prompts live in the prompts folder and are loaded by name. Typed errors per layer (`ExternalAPIError`, `LLMOutputError`, `UserInputError`) reach the user with their own message.
- External responses stay cached in PostgreSQL. CORDIS and organisation data come from OpenAlex filters, not free search.

**Management and Implementation**
- The Workspace work plan becomes a typed model mirroring Part B §3: `WorkPackage` (number, title, lead, start, end, objectives, tasks, partner roles), `Deliverable` (number, name, WP, lead, type, dissemination level, due month), `Milestone` (number, name, WPs, due month, verification), `Risk` (description, likelihood, severity, WPs, mitigation), `StaffEffort` (partner × WP person-months), `Subcontract` (partner, task, cost, justification), `PurchaseCost` (partner, category, cost, justification) and a consortium capacity text.
- Existing Workspaces are migrated: old work packages, deliverables, milestones, effort and risks are mapped into the new model on load. Unknown or malformed rows are kept aside and reported, never crash the load.
- The Project Manager agent gets a "Draft work plan" Action that fills all §3 tables in one structured output, using the existing tools within its allowlist.
- The Planner's Management and Implementation checks become pure rule functions over the typed model, returning a list of findings.

**Financial Administration/Budget**
- The `Costs` model is replaced by a per-partner budget: monthly personnel rate, other costs and administrative data (PIC, legal entity type, SME, non-profit). Personnel = person-months from staff effort × monthly rate. Subcontracting and purchase costs come from the §3 tables. Indirect = 25% of (personnel + purchase + other); subcontracting is excluded.
- Funding rates come from the existing funding rules table per programme and action type. Budget maths is a pure function from (Workspace, call) to a budget result with per-partner rows, totals, the call-cap check and warnings.
- The budget planner moves from Funding Rules into the 🧾 tab. The Funding Rules tab keeps rates and rules only.
- The Project Manager agent gets a "Draft budget justification" Action (structured output: one justification per main cost item, per WP).
- The Pager-Proposal costs part and B3 Implementation read from the new budget and §3 model.

**EU Funding for Startups**
- Its own page and route, "EU Funding for Startups", linked from the landing and Overview pages. It reuses the app's design system, robots and typed error display. Sections in order: overview, Startup Profile, eligibility at a glance, best matching calls, PM Organisations; the extensions follow (get ready to reach out, other EU routes, FAQ).
- A new Startup Profile model (expertise text, domain keywords, country, team size, founding year, optional TRL, possible roles, past grants, available time), saved per user account, separate from Workspaces.
- Eligibility at a glance is a pure rule function: the EU SME definition (headcount and turnover or balance-sheet thresholds), the funding rate per action type, and the country status (Member State, Associated Country, Widening country) from the existing rules table.
- A new "Find matches" Action, its own graph: (1) embed the profile and rank open calls with the existing call embeddings and hybrid search; (2) find matching CORDIS Projects through OpenAlex filters and rank their coordinating organisations as PM Organisations (by number and recency of coordinated matching projects); (3) one structured LLM call writes, per call, why it fits, the role the startup could play and the Scope items it answers. Tool allowlist and tool budget as for every agent.
- Output: top open calls and top PM Organisations, each with public CORDIS or organisation links and the disclaimer. No personal contact data is collected or shown. Results are saved with the profile.
- Extensions, each separable: a "Draft outreach" Action (structured output: pitch email per PM Organisation and a one-page Capability Statement); typical SME EU contribution from matching CORDIS Projects; a static guide to other EU routes for startups and an FAQ; a shortlist; a "new since last visit" badge; "Open a Workspace from this call" in the consortium app with the startup as first partner.
- The page is discovery only. Commercial features that need a second user side (see Further Notes) are out of scope.

**Accounts, roles and sharing**
- New tables: users (email, password hash using a modern adaptive hash), sessions (or signed session cookie), workspace memberships (user, workspace, role), share tokens (hash of token, workspace, role, expiry, revoked flag, created by).
- Registration requires an invite code from the settings (configurable; can be empty locally).
- Session via an httpOnly, SameSite cookie. The frontend no longer carries the Workspace ID as a credential.
- One authorization dependency on every Workspace route checks membership and the minimum role (viewer to read, editor to write and run Actions, owner to manage members and share tokens). Startup Profile routes check ownership.
- Share tokens are random, shown once, stored hashed, scoped to one Workspace and one role, expiring, and revocable. Opening one adds a membership.
- `?ws=` access is removed. Old links show a "please sign in" message.

**Safeguards**
- The guard fails closed. When the guard call raises, the message goes to a restricted run with no tools that answers only from Workspace data, or is refused with a clear message.
- Each graph declares its tool allowlist. The tool node rejects any tool outside it. The per-run tool budget (8) is counted in graph state and enforced in code.
- Agent context moves from a process-global dictionary to a request-scoped context variable, set at the start of each run and cleared at the end.
- Each allowed agent-data key gets a Pydantic schema. `PATCH /agent-data` validates against it and returns `UserInputError` on mismatch. Planner checks accept only validated models.
- At startup the app fetches the OpenRouter model list (cached), checks every configured model ID and price, and logs and exposes problems. A configured fallback model is used when the chosen one fails with a model-not-found or provider error, and the response says which model answered.
- The existing health endpoint is extended with database, LLM provider and model-check status.

**Privacy and observability**
- A Workspace setting "Share traces with LangSmith" defaults to off. Runs for Workspaces with it off are not traced.
- When on, a redaction step replaces proposal texts, idea, consortium names, partner data and budget figures with placeholders in trace inputs and outputs. Metadata (model, tokens, cost, latency, tool names) stays.

**Frontend**
- A shared error and toast component. Every save and Action call shows typed error messages and a retry. Autosave keeps unsaved edits locally until the save succeeds.
- The planning page is split into one component per tab plus hooks for data loading, autosave and Actions.
- The six generated views get typed view props, and `@ts-nocheck` is removed.

**Evals**
- A regression suite of a few representative cases per core AI function (search ranking, RAG answer, tool choice, Pager/Four Page scoring, budget justification, startup matching) runs on recorded LLM responses in the normal test run on every change. A live mode re-records and scores with real models before a release.
- A second judge model from another provider scores drafts with the same rubric. Agreement between the two judges is reported.
- Tool-scenario evals add an answer-quality score (LLM-as-judge against a reference answer).
- Eval results are written to the existing results file and summarised in the evaluation report with before and after numbers.
- A coverage gate is added to the test command.

**Deployment**
- Dockerfiles for the backend and frontend, and a Compose file with PostgreSQL + pgvector, environment from an env file, and health checks.
- Public demo: frontend on Vercel, backend on Render, managed PostgreSQL with pgvector on Neon. Secrets are set in each platform's environment settings. Release = merge to `main`, then automatic deploy, then health check. OpenRouter key with a spending cap.

**Documentation**
- An ethics and audit document, the README updates (goal paragraph, capstone mapping, test counts, Medium 4 separated, showcase link, deployment and configuration), and the agent spec in sync. GLOSSARY gains: PM Organisation, Startup Profile, Share token, Role, Budget justification.

## Testing Decisions

- **One seam: the HTTP API.** Backend behaviour is tested through the FastAPI test client, as a frontend would call it, with LLM and HTTP calls replaced by recorded responses. Tests assert on responses and on what a later request returns, never on internal functions or graph state.
- **Pure rule functions are also tested directly**, because their interfaces are small and stable: budget maths, funding rates, eligibility rules, Management and Implementation checks, share-token expiry and role rules, and redaction.
- **UI: Playwright user journeys** for sign-in, sharing with a role, editing §3 tables with autosave failure and retry, the budget tab, and the startup discovery path.
- **What makes a good test here:** it describes a user-visible behaviour ("a viewer cannot run an Action", "a revoked share link returns 403 and the user stays signed in", "guard down + injection message → refused or tool-less answer", "budget for an IA for-profit partner uses 70%"), survives refactoring, and uses recorded responses so it is deterministic and costs nothing.
- **Modules under test through the seam:** accounts and authorization, share tokens, guard and safeguards, agent-data validation, model checks and fallback, the Management and Implementation and Budget Actions, startup matching, tracing opt-in and redaction, and the failure paths (`LLMOutputError` after retries, `ExternalAPIError`, Evaluator terminate and revise, resume after interrupt).
- **Prior art:** the existing API tests with the shared test client and fixtures, the per-version backend test files, the eligibility and search-and-rules tests for pure rules, recorded Portal responses in the test fixtures, and the existing Playwright spec files.
- **Done** means `ruff check`, `ruff format --check`, `pytest` with the coverage gate, the frontend type check and Playwright all green.

## Out of Scope

- Full-Proposal (dropped; the card is removed rather than shown as "coming soon").
- Export of drafts to Word or PDF, and export of the meeting agenda.
- In-app messaging or matchmaking requests between startups and PM Organisations. EU Funding for Startups is discovery only, and contact happens outside the app.
- Collecting or showing personal contact details of real people.
- Single sign-on, OAuth providers, email verification and password-reset emails (an owner or admin resets access instead).
- A model comparison experiment. gpt-6-luna stays the default.
- Partner-reviewed large evaluation sets (a small labelled set is used now; a larger one is future work).

## Further Notes

- Deadline: Thursday 2026-12-10 at 18:00. The version plan is in the capstone section of the roadmap (v2.0–v2.7), and gains EU Funding for Startups and the Management and Implementation reshaping.
- Agreed cut order (decided by the user): first the EU Funding for Startups extensions (in reverse story order: the Workspace bridge and the "new since last visit" badge first, the outreach drafts last), then `@ts-nocheck` typing, the bias test, the coverage threshold, and a smaller Budget (rule-based cost categories plus the LLM budget justification only). Never cut: the EU Funding for Startups core, the reshaped Management and Implementation, the safeguards, accounts, evals and deployment. The agent never applies a cut on its own: if time looks too short, it asks the user early whether to extend the deadline or to cut, and only the user decides.
- Commercial roadmap (beyond this spec, for real users): PM Organisations claim and verify their profile and post "partner wanted" needs, so startups can send intro requests in the app (a two-sided marketplace); a free tier for startups with paid plans for PM Organisations and consultancies (unlimited Workspaces, team seats, priority matching); email alerts for new matching calls; a verified-partner badge; CRM export; multilingual pages. Accounts, roles, the Startup Profile and saved matches built in this spec are the foundation for it.
- Naming: the user wrote "Startapps"; the page is named "EU Funding for Startups" unless the user says otherwise.
- Sources of truth: `AE.CAP_afa.md` (capstone brief, reviewer scoring, review topics), the Sprint 3 review suggestions, and the existing SPEC and ADR.
- Real organisation names keep the "suggestions only, not affiliated" disclaimer (decision 2). Researchers appear only in paper citations.
- The issues and pull requests produced from this spec are evidence for the "Agentic coding techniques" review topic.
