# 23: Evals

**Spec:** `.scratch/capstone/spec.md`

**What to build:** A small regression eval suite (search ranking, RAG answer, tool choice, Pager/Four Page scoring, budget justification, startup matching) on recorded responses that runs in the normal test run on every change, plus a live mode that re-records and scores before a release. A second judge model from another provider, with judge agreement reported. An answer-quality metric for tool scenarios. Results in the results file and the evaluation report, with before/after numbers and how they improved the project.

**Blocked by:** 13: "Draft work plan" Action, 15: Budget justification Action, 17: EU Funding for Startups: "Find matches"

**Status:** done (2026-12-08, commit b5b2762; second judge Claude Haiku 5.5 chosen by the user; full suite with 2–3 cases per function; replay at the LLM boundary)

- [x] The regression suite runs in the normal test run and fails when a recorded case regresses (`backend/tests/test_evals.py` replays 27 recorded cases in 7 suites from `backend/eval/recorded/`)
- [x] Live mode documented and run once; results committed (`uv run --group eval python -m eval.live`, run on 2026-12-08, about $0.07; README)
- [x] Evaluation report updated (`docs/evaluation-report.md` "Regression suite", `docs/eval-results.json` "regression")
- [x] Second judge from another provider with judge agreement (`claude-haiku-5.5`; 82% of 17 judged cases)
- [x] Answer-quality metric for the tool scenarios (0.80; right tool and arguments 100%)
- [x] Before/after and how the evals improved the project (`backend/eval/findings.md`): a Pager without a budget now says "The budget is not planned yet" instead of "Total costs: €0" (flagged in 4 of 4 evaluations → 0 of 4)

## Results (live run 2026-12-08)

| Suite | Cases | Result |
|---|---|---|
| search_ranking | 3 | relevant call in the top 3: 1.00 |
| rag_answer | 3 | answer quality 0.93 |
| tool_choice | 11 | right tool and arguments 100%, answer quality 0.80 |
| drafts | 3 | B3 names the section 3 codes 1.00; 2 drafts just under the 0.6 line (about 1 point of 15 noise between runs) |
| work_plan, budget_justification, startup_matching | 2, 2, 3 | 1.00 |

Gates: `uv run ruff check`, `uv run ruff format --check` and `uv run pytest` green (447 passed, coverage 93.6%).

## Carried over (see `.scratch/capstone/carry-over.md`)

- [x] C44: the Four Page B3 names every work package and deliverable code of section 3 (`drafts/four-energy-b3`)
- [x] C56: Scope items measured: 12 proposed over 3 Startup Profiles, all 12 kept as exact quotes (`startup_matching`)
- [x] C70: an eval case with an affiliated entity before an unnamed beneficiary: the work plan keys effort and lead to the right partner number (`work_plan/affiliated-before-unnamed`)
- [x] New C71 (24): a long OpenAlex query from the agent can return unrelated papers
- [x] New C72 (24): the Startup matching eval does not label which PM Organisations are relevant
- [x] C22 note: `test_a_draft_paused_after_the_call_changed_leaves_no_checkpoint` failed once in a full run, passed alone and in the next two full runs
