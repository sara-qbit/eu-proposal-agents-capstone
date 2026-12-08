### How the cases were chosen and judged

- **Representative tasks:** 3 search ideas (energy AI, cyber AI, quantum chips) over a fixed pool of
  14 real Portal calls; 3 RAG questions with written reference answers; the 11 tool scenarios of
  the earlier tool eval, now with a reference answer each; 2 Pager drafts and 1 Four Page draft on
  real calls; 2 "Draft work plan" and 2 budget justification consortia (one with an unnamed
  affiliated entity before an unnamed beneficiary, C70); 3 Startup Profiles (cyber, soil, battery).
- **Success criteria** are written per case in `backend/eval/cases/*.json` (for example: the
  relevant call in the top 3, every main cost item justified, the pilots work package keyed to
  partner number 3). Scores the code computes (ranking, coverage, grounding, codes named) need no
  judge; answer quality and the drafts are scored by both judges with the same rubric.
- **No silent regressions:** `tests/test_evals.py` replays every recording through the app's code
  in the normal `uv run pytest`. It checks code, schemas, partner numbering, grounding filters and
  scoring; prompt or model changes need a live run (`python -m eval.live`) before a release. A
  mutation check (breaking the partner keying in `tables_from_draft`) makes both work plan cases
  fail.
- **Run to run noise:** the same unchanged Four Page Action scored 9/15 and then 8/15 in two live
  runs, so single-run totals move by about one point. Single scores are read case by case, not as
  a trend.
- **Tool scenarios** run the agent's first step as its graph builds it (same persona, tools and
  system message, `agent_system_text`), then the tool and the answer; the full agent loop is
  covered by the work plan and draft suites.
- **Live runs** compare each case with the recording it replaces and list the lower ones under
  "Lower than the previous live run".

### What the evals found and what we changed

1. **Pager "Total costs: €0" (fixed).** Before: all 4 Pager evaluations (2 drafts × 2 judges) marked
   the Costs part down as "€0, incompatible with a multi-partner project". After: a Pager written
   before the budget exists says "The budget is not planned yet; the call budget per project is
   …" (`auto_parts` in `agents/drafting.py`, test in `test_v03_backend.py`). No evaluation says €0
   any more (4 of 4 → 0 of 4); 3 of 4 note that the budget is still to be planned, which is
   the right feedback.
2. **Tool answers judged without the context the agent had (eval fixed).** The first run gave the
   judges only the tool output, so facts the agent took from the call brief counted as
   unsupported; the case setup also left the call unindexed and arXiv off. With the judges given
   the same context as the agent: answer quality 0.78 → 0.80, `kb-ai-act` 0.5 → 0.9.
3. **C70 holds:** with "Partner 2 (Spain)" at partner number 3, the work plan keys the pilots lead
   and effort to number 3 and the budget justification keys personnel to the right work packages.
4. **C44 holds:** the Four Page B3 names every work package and deliverable code of section 3.
5. **C56 measured:** the default model proposed 12 Scope items over 3 profiles and all 12 were
   quoted word for word, so the exact-quote rule stays.
6. **Open:** `tool_choice/papers` fell from 0.7 to 0.5 when the agent wrote a longer OpenAlex query
   that returned unrelated papers (carry-over C71). The two judges disagree on 3 of 11 tool answers
   (`claude-haiku-5.5` is stricter about a missing confirmation, more lenient about an honest "none
   found"), which is why both are reported.
7. **PM Organisation relevance (C72, ticket 24):** `org_relevance` (top 3 organisations with a
   CORDIS Project on the case's keywords): soil 1.00, battery 1.00, cyber 0.33 (carry-over C74).
8. **Long paper queries fixed (C71, ticket 24):** request words are dropped from OpenAlex
   searches and an off-topic result is searched again with fewer keywords: `tool_choice/papers`
   0.5 → 1.0.
9. **Citations exist (ticket 24):** the `ideas` suite checks every cited paper in OpenAlex:
   12 of 12 found. See `docs/bias-and-grounding-audit.md`, also for the country bias audit.
10. **Run-to-run noise:** `tool_choice/cordis-threat` chose `search_knowledge` (sources: cordis)
    instead of `find_cordis_projects` in the 2026-12-08 run (carry-over C75).
