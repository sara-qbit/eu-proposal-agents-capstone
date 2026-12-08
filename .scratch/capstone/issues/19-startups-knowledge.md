# 19: EU Funding for Startups: knowledge (extension)

**Spec:** `.scratch/capstone/spec.md`

**What to build:** The typical EU contribution an SME partner received in similar CORDIS Projects; a short guide to other EU routes for startups (EIC Accelerator and Pathfinder, cascade funding open calls, EIT communities, European Digital Innovation Hubs); an FAQ (IP ownership, Consortium Agreement, payment timing, reporting).

**Blocked by:** 17: EU Funding for Startups: "Find matches"

**Status:** done. Data source (the user's choice): the CORDIS open data participants (SME flag, EU contribution), imported by `uv run python -m app.import_cordis`; OpenAlex has only project totals.

- [x] Test: typical SME contribution computed from recorded CORDIS data (`backend/tests/test_startup_knowledge.py`, real rows in `fixtures/cordis_organization.csv`)
- [x] Guide and FAQ visible on the page with official links (`frontend/e2e/v33.spec.ts`)
