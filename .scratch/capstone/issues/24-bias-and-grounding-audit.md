# 24: Bias and grounding audit

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Measure the country distribution of suggested organisations and PM Organisations against the EU distribution and report it, with a mitigation if skewed (for example a Widening-country boost). Check that every cited paper exists in OpenAlex.

**Blocked by:** 17: EU Funding for Startups: "Find matches"

**Status:** done (the bias test is in the agreed cut order; only the user decides to cut)

- [x] Bias results and any mitigation written up (`docs/bias-and-grounding-audit.md`: Widening 8.8% → 22.4% with the Widening quota; PM Organisations not skewed)
- [x] Test: a made-up citation is flagged (`tests/test_grounding.py::test_a_made_up_citation_is_flagged`; the Idea card shows "⚠️ not found in OpenAlex"; live: 12 of 12 cited papers found)

**Done (2026-12-08):** carry-over C61, C71, C72 solved; new C73, C74, C75 (owner 27). Gates: ruff check, ruff format --check, pytest 474 passed (coverage 94%), frontend tsc + eslint clean.
