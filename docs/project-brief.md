# Project brief (the user's original words)

> Saved verbatim from the user on 2026-11-16. Where a point below differs from a later decision,
> the decision in `CLAUDE.md` wins. Those points are:
> - Point 2, "RIA and IA": scope widened by the mockup to Horizon Europe RIA / IA / CSA, Digital Europe,
>   CEF and closed H2020 calls (`CLAUDE.md` › Scope).
> - Point 2, "One-pager / 4 page / full-proposal": named "Pager-Proposal", "Four Page Proposal" and
>   "Full-Proposal" (Full-Proposal shown as "coming soon", built in the Capstone).
> - Point 3, "or one of them": decided as both: OpenAlex always, plus arXiv for technical/engineering calls (decision 6).
> - Point 5, "ask me to paste it": the mockup is in `docs/mockup/eu-funding-agents-site/`.
>
> The **engineering practices and common mistakes** at the end are obligatory and unchanged.

---

1. First the project should follow the requirements and everything written in Use Case.md.

2. I want to create  a project for EU Funding project, I will use mattpokock skills, so show me the instructions that should I write you, , the type of EU calls are RIA and IA. it creates the One-pager proposal, and the 4 page proposal and full-proposal (in bar item in website, written: under development)
the project> I want that it create and needed agents for making the project, and allocate the specialist knowledge to each agent.

3. arXiv and OpenAlex API will be used. or one of them depending on the discussion of the specs.

lets define the langGraph agent

4. OpenWiki is an open-source command-line tool from LangChainis used One shared source of truth. Every agent reads the same openwiki/ folder, which is linked from AGENTS.md and CLAUDE.md. Lower token cost and faster starts. Agents read the short wiki first and open source files only when they need more detail. The docs say this makes work "faster and cheaper in tokens." That saving repeats for every agent and every task. OpenWiki helps the coding agents that build your project, like claude code. It is not a component of the agents inside your app. The research agents in your app would still use their own knowledge base, which in your plan is RAG over PostgreSQL.
For Sprint 3 project, it could still help in two ways: Development: Generating a wiki for the repo would give me and any other coding tool consistent context across sessions. Last time, nothing from our discussion was kept. A wiki inside the repo stays with the code. Your review: The wiki covers architecture and technical decisions, which supports the documentation requirement. It also uses LangSmith tracing, which is already in your plan.

5. building the website with Next.js, I already created mock up of the website how it look like. ask me to paste it for you.

## Engineering practices (obligatory)

if necessary use good engineering practices:

- Python — the lingua franca of AI engineering
- Pydantic — data validation and settings management built on Python type hints; the de facto schema layer for LLM tool calls and FastAPI request bodies
- FastAPI — the standard for building lightweight AI service APIs
- uv — fast, modern Python project and package management
- Ruff — an extremely fast Python linter and formatter that replaces the older Flake8 / Black / isort stack
- python-dotenv — loads API keys and other secrets from a local .env file into environment variables, keeping credentials out of source control

## Most common mistakes in Python AI Engineering projects (obligatory to avoid)

- **Structured output via prompt instructions instead of a schema.** The expected JSON format is described in the prompt text rather than enforced with the API's structured-output support (e.g. a Pydantic model or JSON schema passed to the model).
- **Weak error handling.** Errors are either not handled at all or caught with a single catch-all except Exception, with no distinction between API failures, validation errors, and user input problems.
- **Prompts hardcoded in the code.** Prompts are embedded as strings inside functions instead of being kept in separate files or a dedicated module, which makes them hard to review, version, and change.
- **No uv for project and dependency management.** Dependencies are installed ad hoc or listed in an unpinned requirements.txt instead of being managed through uv with a pyproject.toml and lockfile.
- **Unclear or incomplete README.** The README does not explain what the project does, how to install and run it, or how it is configured.
- **No scoping or iterative versions.** The project is not scoped to a clear MVP and then extended in versions; everything is attempted at once, with no visible progression.
- **No tests.** There are no unit tests for core logic, and no tests that mock LLM calls.
- **Code does not follow PEP 8.** Inconsistent naming, formatting, and line lengths; no linter or formatter (e.g. ruff) is used.
- **No separation of concerns.** The code is a single monolithic script instead of a module structure where LLM calls, prompts, business logic, and I/O are kept apart.

---

## Additions (the user's words, verbatim, 2026-11-16)

> Already reflected in `CLAUDE.md` (decisions 4–7, Scope) and in the mockup's `SPEC.md`.

### Addition 1: scope, mockup and obligatory rules

I want to add another thing: yes it's the mockup, extract it, another thing, it is not only RIA and IA, check the mock up website, I extend the scope little bit. please ask me always. also the mock up website not finished yet, the Impact part and the Management and Implementation part will be done through out the building our specs using mattpocock, domain terms are in website, not only RIA, IA, CSA, there are also funding types, please everything in the zip file. other engineering rules and requirement are written in Use Case.md that must be taken into account, those also are very much important and obligatory.

### Addition 2: Evaluator Agent, Impact, Management and Implementation, real calls, knowledge sources

we have to add Evaluator Agent, of course, who can give a feedback. the content of Impact will be in this project, throught building specs with mattpockock we have to do it along with management and Implementation item. these two items are not complet. we need to define and complete them, which agent will do it and how.About Build Financial Administration/Budget and Full-Proposal (Capstone Project), yes correct.
in the project is there any way how to extract the real call ??
OpenAlex and arXiv do not contain open calls, that knowledge will be used by the Scientific Excellence Agent and Project Manager agent in finding best idea and excellence, impact and implementation and abstract of the one pager and 4 pages proposal. for call of technical engineering the both will be considered arXiv and OpenAlex.

> Answer to "is there any way to extract the real call?": yes. The EU Funding & Tenders Portal public
> search API, decided for Sprint 3 (decision 7, `SPEC.md` § 4).
