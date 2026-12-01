# Website specification: EU Proposal Funding Agents Supporters

## 1. Purpose

A web app that helps a consortium of partners find an EU funding call, check eligibility, build the best consortium, develop an excellent idea, plan and budget the project, and generate proposal drafts. Specialised AI agents guide each step. The current version is a clickable mockup; this spec describes everything it contains so it can be rebuilt as a real project.

**Golden rules for all content** *(updated 2026-11-16, decisions 2 and 7)*
- **Real organisation names** (universities, companies, research organisations) from OpenAlex, CORDIS and the Funding & Tenders Portal **may be shown**. Every page that shows them carries the disclaimer: *"Data from OpenAlex and CORDIS. Organisations listed are suggestions only and are not affiliated with this website."* Never imply partnership or endorsement; no logos.
- **Researchers (people) are named only inside paper citations** (author lists). Partner suggestions name organisations, never individual people (GDPR).
- **The user's own partners:** each partner has an **optional name**. If given, show "Name (country)", e.g. "University of Oslo (Norway)"; if empty, show **"Partner N (country)"**. A small note under the field says the name is sent to the AI model.
- **Calls are real**, from the EU Funding & Tenders Portal. The example calls in section 4 are kept only as an **offline fallback**, and are labelled "Example call" whenever shown.
- Agents run in **preview mode** when no AI connection exists: they answer with templates built from the user's inputs and show a yellow note saying so. With an AI connection, they answer live.

## 2. Global design

- **Font:** Inter (Google Fonts), fallback `system-ui, -apple-system, Segoe UI, sans-serif`.
- **Colours:** text `#111827`, secondary text `#4b5563`/`#374151`, borders `#e5e7eb`, light panels `#f6f7f9`. Primary blue `#0b62e8` (dark variant `#0b56cc`), deep navy `#0b1f4d` for banners, gold accents `#fbbf24`/`#fcd34d`, success green `#16a34a`, warning amber `#b45309`/`#fffbeb`, error red `#b91c1c`/`#fef2f2`, purple for the Scientific Excellence Agent `#6d28d9`/`#faf5ff`, teal for the Project Manager Agent `#0e7490`/`#ecfeff`.
- **Shapes:** rounded cards (radius 14–20px), pill badges, pill-shaped tab bars.
- **Robots:** small original robot illustrations in inline SVG with gentle CSS animations (bobbing, blinking, writing). Respect `prefers-reduced-motion` (no animation).
- **Responsive:** flexbox with wrapping; works from phone width to desktop. Max content width ~1120px.
- **Accessibility:** real buttons and links, labels on every input, `aria-pressed` on toggle buttons, `aria-current="page"` on the active menu item, `aria-live` on results that update.

### Header (on every page)
- Logo: three original robot heads side by side (centre one larger), dark heads with white eyes and blue antenna tips.
- Site name: **EU Proposal Funding Agents Supporters**.
- Main menu (top navigation bar, active item bold and underlined):
  1. Overview
  2. Search Horizon Projects
  3. Eligibility Criteria
  4. Planning & Preparation
  5. Pager-Proposal
  6. Four Page Proposal
  7. Full-Proposal

## 3. Shared data (state shared across pages)

Pages 2–6 share one state, so changes in one page appear in the others:

- **Selected model** (`model`): the LLM chosen in the Overview page's model selector. Default **gpt-luna-6**.
- **Selected call** (`target`): a real call from the Funding & Tenders Portal (or an example call in offline fallback), or "General rules · RIA / IA / CSA". Set from Search ("Check eligibility →"), or from any "Your call" / "Check against" selector.
- **Consortium** (`partners`): list of `{ id, name?: string, country, status: "MS" | "AC" | "OTHER", type: "HE" | "RES" | "PUB" | "SME" | "COMP" | "NGO", gep: boolean }`. Default: Partner 1 (Germany, MS, university, has GEP), Partner 2 (Spain, MS, SME), Partner 3 (Norway, AC, research organisation, has GEP).
- **Search inputs:** project idea text, "Other key search and expertise" text (also used as team expertise by the agents), filters.
- **TRL:** initial TRL and targeted TRL (defaults 3 → 5).
- **Fed knowledge for the Scientific Excellence Agent:** projects (name + reusable results), publications (one per line), team expertise, answers to the five key questions, generated ideas, chosen idea.
- **Planning data:** project duration, work packages, preparation checklist, costs per partner.
- **Chat histories** for each agent.

## 4. Calls

**Real calls (decision 7).** Calls come from the EU Funding & Tenders Portal public search API (`https://api.tech.ec.europa.eu/search-api/prod/rest/search`, public key `SEDIA`), covering Horizon Europe, Digital Europe, CEF and closed H2020 calls. For each call the backend reads: identifier, title, action type, deadline, status (Forthcoming / Open / Closed), budget per project, **expected outcomes and scope** text, and call conditions. Calls are cached in PostgreSQL; the backend filters by deadline itself, because some old calls are wrongly flagged "Open". Eligibility rules not stated in the call text come from the general rules below.

**Example calls (offline fallback only, labelled "Example call").** Used when the Portal API is unavailable.

Each call has: id, match score, programme, action type, cluster (Horizon Europe only), title, "why it fits" text, deadline, budget per project, search tags, eligibility rules, and a scope text with the expertise it demands.

| id | Prog. | Type | Cluster | Title | Deadline | Budget | Special rules |
|---|---|---|---|---|---|---|---|
| c1 | HORIZON | RIA | 5 Climate, Energy & Mobility | AI-driven grid flexibility for renewable-heavy regions | 15 Apr 2027 | €6–8M | Standard |
| c2 | HORIZON | IA | 4 Digital, Industry & Space | Digital twins for circular manufacturing | 22 Feb 2027 | €10–12M | Needs an industrial partner (SME or company) |
| c3 | HORIZON | RIA | 1 Health | Early detection of neurodegenerative disease with multimodal data | 11 Apr 2027 | €7M | Needs a clinical partner (public body, e.g. hospital) |
| c4 | HORIZON | IA | 6 Food, Bioeconomy & Environment | Climate-resilient soil and water management | 17 Feb 2027 | €5–6M | At least 4 partners |
| c5 | HORIZON | CSA | 2 Culture, Creativity & Inclusive Society | Networks for inclusive digital public services | 12 Mar 2027 | €2M | 1 partner is enough |
| c6 | HORIZON | RIA | 3 Civil Security for Society | Next-generation tools for crisis communication | 20 Nov 2027 | €4M | EU Member States only |
| c7 | DIGITAL | Simple Grant | – | Testing and experimentation facilities for edge AI | 24 Mar 2027 | €8M | Only EU/Digital-Europe-associated countries; no GEP rule |
| c8 | CEF | Works | – | Cross-border smart energy grid infrastructure | 10 Jun 2027 | €15M | Partners from at least 2 Member States; Member States only |
| c9 | H2020 | IA | – | Smart grid demonstration projects (past programme) | Closed (2020) | €10M | Closed, for learning only |

**Standard Horizon Europe rule (RIA/IA):** at least 3 independent organisations from 3 different EU Member States or Associated Countries, at least 1 in an EU Member State. **CSA:** 1 organisation from an EU or associated country. **Gender Equality Plan (GEP):** required for universities, research organisations and public bodies from EU/associated countries (Horizon Europe only). Partners from other countries can join but usually without EU funding.

## 5. Pages

### 5.1 Overview (`index`)
- **⚙️ Model selector** (decision 1), in the **top-left corner of the Overview page only**: a small button "⚙️ Model: gpt-luna-6" that opens a short list. Options: **gpt-luna-6 (default)**, Opus 5.5, Gemini (free), Llama (free). The choice applies to all agents. Kept on the Overview page so model settings stay apart from the working pages.
- Heading "Overview" with an animated robot that holds a pencil, writes on paper (blue lines appear), laughs and bobs.
- **Hero banner** (deep navy night-to-dawn sky, rising golden sun, twinkling gold stars, three small robots walking along the horizon, the last carrying a golden page). Original illustration, not the EU logo or flag.
  - Eyebrow: "HORIZON EUROPE"
  - Headline: "Your proposal Planning and Preparation become easy with AI Agents."
  - Text: "A team of AI agents that finds the right EU Funding Calls, check your eligibility, and helps you create best proposal with Best Idea, Excellence Science Quality, Advanced Management and Implementation Strategies, and measurable Impact."
  - Button: "See how it works"
- Italic paragraph: "Horizon Europe calls are long, complex, and each has its own rules, so strong ideas often miss out. Our AI agents guide you step by step: the Search Agent 🔭 finds the right call, the Eligibility-Checker Agent ✅ confirms eligibility, Planner 🗺️ maps your work plan, and the Scientific Excellence Agent ⚛️🤖 and Project Manager Agent 🧭🤖 write your Pager and Four Page proposals together."

### 5.2 Search Horizon Projects
- Heading with an animated robot sweeping a telescope with a golden beam. Agent: **Search Agent 🔭**.
- Intro: "Describe your idea and the Search Agent 🔭 scans Horizon Europe calls for the best fit, ranked by how well they match."
- Search panel:
  - "Describe your project idea" search box + button "Search with Search Agent 🔭".
  - "🧠 Other key search and expertise" text area (comma-separated keywords and team skills). Also used in matching, and fed to the agents as team expertise.
- Filter sidebar:
  - **Funding Type** tick boxes: Horizon 2020 Framework Programme, Digital Europe Programme, Connecting Europe Facility (CEF). None ticked = all programmes.
  - **Cluster** select: All clusters, 1 Health, 2 Culture/Creativity/Inclusive Society, 3 Civil Security, 4 Digital/Industry/Space, 5 Climate/Energy/Mobility, 6 Food/Bioeconomy/Environment.
  - **Action type** toggles: RIA (Research & Innovation), IA (Innovation Action), CSA (Coordination & Support). Only filters Horizon-type calls.
  - **Your consortium** box: summary ("3 partners from Germany, Spain, Norway"), "Edit partners" button (goes to Eligibility), tick box "Only show calls my consortium qualifies for".
  - "Clear all filters" link.
- Results: "N calls match", ranked by match score. Each call card: match score ring (green ≥80%, amber below), programme badge, action type badge, cluster badge, title, why it fits, deadline, budget per project, eligibility badge (✅ "Your consortium qualifies" / ⚠️ "Consortium doesn't qualify yet · reason" / 🔒 "Closed call · for learning only"), Save/Saved star toggle, "Check eligibility →" button (selects the call and opens Eligibility).
- Matching: any word (2+ letters) from the idea text or expertise text found in the call's title, tags or cluster name.

### 5.3 Eligibility Criteria
- Heading with a robot holding a clipboard where green ticks appear. Agent: **Eligibility-Checker Agent ✅**.
- "Check against" select: General rules · RIA / IA / CSA, or a specific call.
- Consortium editor: cards "Partner N" with **Name (optional; note: "This name is sent to the AI model")**, Country (text), Country status (EU Member State / Associated Country / Other country), Organisation type (University / Research organisation / Public body / SME / Large company / NGO), GEP tick box (only for university, research organisation, public body outside "Other"). Remove partner; "+ Add partner".
- Right column:
  - "Checking against" navy box: call title, programme/type/deadline, list of the call's conditions.
  - Verdict: green "✅ Looks eligible", red "⚠️ Not eligible yet", or grey "🔒 Closed call".
  - Checklist with ✓ / ✕ / ! icons: consortium composition, only-Member-States rule, allowed countries, required partner types, Gender Equality Plan, funding for other countries (warning), missing details (warning).
  - "Before you submit" checklist (submit in the EU Funding & Tenders Portal before the deadline; complete all parts and annexes; respect page limits; check extra topic conditions).
  - Note that call conditions are examples; "← Back to calls".

### 5.4 Planning & Preparation
Heading with a robot and stacked gold coins. A **"Your call"** selector applies to all sub-items. Sub-items as a pill tab bar, in this order:

1. **🤝 Best Partners** (opens first)
2. **💡 Scientific Excellence/Best Idea**
3. **🌍 Impact** – **in Sprint 3 scope (decision 5)**; the mockup shows a placeholder. Content, agents and behaviour are defined through the spec process (/grilling) and recorded in `docs/SPEC-agents.md`.
4. **🗓️ Management and Implementation** – **in Sprint 3 scope, incomplete in the mockup (decision 5)**; completed through the spec process (see 5.4.3).
5. **🧰 Preparation**
6. **🤖💶 Funding Rules**
7. **🧾 Financial Administration/Budget** – "This section is coming soon in the Capstone Project." (Capstone, decision 5)

#### 5.4.1 🤝 Best Partners
Two agents with their own animated avatars:
- **⚛️🤖 Scientific Excellence Agent** (purple; robot with a spinning atom above its head): reads the selected call's scope, identifies the expertise it demands, and proposes the **minimum optimum** number of partners.
- **🧭🤖 Project Manager Agent** (teal; robot with headset and clipboard): sets the **manageable maximum**, lists optional partners and gives management notes.

Content:
- If no specific call is selected: message "Please select a call first."
- "I read the call scope" navy panel: call title, scope text (italic), "Expertise this scope demands" chips, "Example scope for this mockup".
- Three summary cards: Minimum optimum (N partners), Manageable maximum (M partners), "TRL a → b · band" with explanation and the call's legal rule.
- **Core partners** cards: "Partner N", "Core" badge, role, organisation type, "Why: …" (linked to scope), skill chips (first chip is the TRL-specific skill).
- **Optional partners** cards (dashed): "Partner N · optional", role, type, reason.
- Project Manager's notes: Partner 1 coordinates and every core partner leads a work package; country spread per call rule; start with core partners; governance (steering committee + executive board if 9+ partners).
- Two chat windows side by side: Scientific Excellence Agent (shares one conversation with the Best Idea tab) and Project Manager Agent.

Logic:
- TRL band by targeted TRL: 1–3 "Fundamental research" (min 3, max 6), 4–6 "Validation and demonstration" (min 4, max 9), 7–9 "Deployment and market" (min 5, max 12).
- Core = band coordinator + scope needs marked core + partner types the call requires + band essential role (mid: Validation and testing; high: Market and exploitation); topped up to the call's legal minimum.
- Optional = non-core scope needs + band extra roles, up to the manageable maximum (at most 5 more than the minimum).

#### 5.4.2 💡 Scientific Excellence/Best Idea
- **TRL bar:** selects "Initial TRL" and "Targeted TRL"; a 9-step bar (grey = already reached, purple = this project, light purple = after the project) and summary text.
- **Scientific Excellence Agent 🔬** feed panel:
  1. Projects whose results you can reuse: name + results; "+ Add project"; remove. When a project is added, the agent confirms in the chat: "📥 Fed: project '…'. I'll build on it in ideas and answers."
  2. Publications (one per line, title or DOI).
  3. Team expertise (shared with Search's expertise field).
  - "💡 Generate ideas" → 3 idea cards: title, summary, builds on, beyond the state of the art, why it's excellent, possible publications, "💬 Discuss this idea".
- **The five key questions** (optional for partners). For each: partners' answer text area and "⚛️🤖 Agent's answer" area with "Ask the agent" / "Ask again"; plus "⚛️🤖 Agent, answer all":
  1. Why bother? (What problem are you trying to solve?)
  2. Is it a European priority? (Could it be solved at national level?)
  3. Is the solution already available? (Product, service, technology transfer)
  4. Why now? (What would happen if this research was not completed now?) – red "Killer question" badge
  5. Why you? (Do you have the best consortium to do this work?)
- **Chat** "Discuss with the Scientific Excellence Agent": always available. Shows a 🧠 line: "Always fed with: call (…) · N projects · N publications · expertise (…) · TRL a → b · N/5 key questions answered". The agent always receives everything fed (call, scope, projects, publications, expertise, TRL, key-question answers, chosen idea).

#### 5.4.3 🗓️ Management and Implementation
> **Status: incomplete.** What follows is the mockup's current content. The full definition (missing content, which agent does what) is completed in Sprint 3 through the spec process and recorded in `docs/SPEC-agents.md`.

- Duration select: 24 / 36 / 48 months.
- Gantt-style timeline: one coloured bar per work package with months and lead partner; month ticks.
- Work package editor: name, start month, end month, lead partner (pill buttons "Partner N (country)"), remove; "+ Add work package". Defaults: WP1 Project management (M1–36, Partner 1), WP2 Research & design (M1–18, Partner 3), WP3 Development & pilots (M12–30, Partner 2), WP4 Dissemination, exploitation & communication (M1–36, Partner 1).
- Planner's tips: missing leads, partners without a work package, missing management WP, missing dissemination/exploitation/communication WP, link WPs to objectives (scored under Implementation).

#### 5.4.4 🧰 Preparation
- Deadline card (from the selected call, editable date) with "N days left".
- Progress bar "X of 10 done" and next step.
- Countdown plan (ticks, dates calculated back from the deadline, red "overdue" label): 12 weeks: form consortium; 10: Pager-proposal; 9: register every partner (PIC in the Funding & Tenders Portal); 8: Four-page proposal; 6: full draft; 4: budget and admin data; 3: ethics and security; 2: internal review; 1: final checks; 0: submit (you can resubmit until the deadline; the last version counts).

#### 5.4.5 🤖💶 Funding Rules
- Cards: Funding rate, Indirect costs, Eligible costs (+ yellow note for non-Horizon programmes).
  - Horizon Europe RIA/CSA: 100%. IA: 70% for-profit, 100% non-profit. Indirect costs: 25% flat rate on eligible direct costs, excluding subcontracting and financial support to third parties.
  - Digital Europe (example): 50% (Simple Grant), 7% indirect. CEF (example): up to 50%, 7% indirect, set per call.
  - Closed H2020 call: no budget planning.
- Budget planner per partner ("Partner N (country)", type, for-profit/non-profit, rate): personnel €, other direct €, subcontracting € → indirect, total costs, EU contribution. Defaults: P1 600k/80k/0, P2 400k/60k/50k, P3 500k/70k/0.
- Summary bar: total project costs, requested EU contribution, own share; check against the call's budget per project (green fits / red above).

### 5.5 Pager-Proposal
- "Your call" selector; grey box listing the inputs used (call, idea, TRL, partners, work packages, budget, fed projects).
- Authors strip: ⚛️🤖 Scientific Excellence Agent (writes the science and impact) and 🧭🤖 Project Manager Agent (writes the work plan, consortium and budget). Each generated section shows a badge with the agent who wrote it.
- Button: **"✨ Generate Pager-Proposal for '<name of the call>'"**.
- Output document (~600 words): The challenge (SEA); Our idea (SEA); Objectives (SEA); Approach and work plan (PM); Expected impact (SEA); Consortium (PM); Budget (PM). Note if the draft was made for another call.

### 5.6 Four Page Proposal
- Same layout; button **"✨ Generate Four Page Proposal for '<name of the call>'"**.
- Output (~1800 words), written by the same two agents, by the Horizon Europe criteria: 1. Excellence (SEA) (objectives and ambition, beyond the state of the art, methodology); 2. Impact (SEA: expected outcomes and impacts, pathways, dissemination/exploitation/communication); 3. Quality and efficiency of the implementation (PM: work plan, consortium, resources, risks).

### 5.7 Full-Proposal
- 📘 card: "Full-Proposal" – "This section is coming soon in the Capstone Project."

## 6. Agents (live AI)

| Agent | Where | Role |
|---|---|---|
| Search Agent 🔭 | Search | Finds and ranks calls |
| Eligibility-Checker Agent ✅ | Eligibility | Checks consortium against general and call rules (rule-based, no AI needed) |
| ⚛️🤖 Scientific Excellence Agent | Best Partners, Best Idea, Pager, Four Page | Reads the scope, proposes minimum optimum partners and expertise; generates ideas; answers the five key questions; chats; co-writes the Pager and Four Page drafts (challenge, idea, objectives, state of the art, methodology, impact). Always fed with all inputs. |
| 🧭🤖 Project Manager Agent | Best Partners, Pager, Four Page | Consortium size, roles, WP leadership, governance, budget split, risks; chats; co-writes the Pager and Four Page drafts (work plan, consortium, resources, budget, risks). |
| Planner 🗺️ | Planning & Preparation | Work plan tips, countdown, funding rules |
| 🧑‍⚖️ Evaluator Agent *(new, decision 4)* | Pager, Four Page (and the sections it reviews) | Acts as an EU expert evaluator: scores the drafts against the call's expected outcomes and the Horizon Europe criteria (Excellence, Impact, Implementation) and gives feedback that the writing agents use to improve. Exact behaviour defined in `docs/SPEC-agents.md`. |

Implementation notes:
- Agents run in a **Python backend (FastAPI + LangGraph)**; the **Next.js** frontend calls it (decision 3). API keys stay in the backend, never in the browser.
- LLM: the model chosen in the Overview selector; **default gpt-luna-6** (decision 1).
- **Knowledge sources (decision 6):** the Scientific Excellence Agent and Project Manager Agent use **OpenAlex** (papers, past EU-funded CORDIS projects, organisations) for the best idea, excellence, impact, implementation and the Pager / Four Page abstracts. For technical and engineering calls they also use **arXiv** (latest preprints, full text).
- Calls come from the **EU Funding & Tenders Portal** API (decision 7), see section 4.
- Every agent prompt includes: call title and conditions, scope, team expertise, TRL range, fed projects, publications, key-question answers, consortium as "Name (country)" or "Partner N (country)", proposed roles, work packages, duration and EU contribution.
- Ideas, key-question answers and drafts are requested as JSON (`{"ideas":[…]}`, `{"answers":{…}}`, `{"title":…,"sections":[{"heading":…,"paras":[…]}]}`); chats stream plain text, max ~150 words.
- Keep a preview/template fallback when the API is unavailable, with a visible note.

## 7. Next steps

- Define and build 🌍 Impact and complete 🗓️ Management and Implementation (Sprint 3).
- Build Financial Administration/Budget and Full-Proposal (Capstone Project).
- ~~Replace example calls with real data from the EU Funding & Tenders Portal.~~ Decided for Sprint 3 (decision 7).
- Add saving (user accounts, shared consortium workspace) so partners can collaborate.
