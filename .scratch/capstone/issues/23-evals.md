# 23: Evals

**Spec:** `.scratch/capstone/spec.md`

**What to build:** A small regression eval suite (search ranking, RAG answer, tool choice, Pager/Four Page scoring, budget justification, startup matching) on recorded responses that runs in the normal test run on every change, plus a live mode that re-records and scores before a release. A second judge model from another provider, with judge agreement reported. An answer-quality metric for tool scenarios. Results in the results file and the evaluation report, with before/after numbers and how they improved the project.

**Blocked by:** 13: "Draft work plan" Action, 15: Budget justification Action, 17: EU Funding for Startups: "Find matches"

**Status:** ready-for-agent

- [ ] The regression suite runs in the normal test run and fails when a recorded case regresses
- [ ] Live mode documented and run once; results committed
- [ ] Evaluation report updated

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C70: an eval case with an affiliated entity before an unnamed beneficiary: the work plan keys effort and lead to the right partner number
