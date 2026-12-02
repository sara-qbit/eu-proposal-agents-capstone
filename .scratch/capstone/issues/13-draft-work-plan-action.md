# 13: "Draft work plan" Action

**Spec:** `.scratch/capstone/spec.md`

**What to build:** The Project Manager agent gets a "Draft work plan" Action that fills all section 3 tables in one structured output from the Call brief, idea, consortium and duration, within its tool allowlist and budget. The user edits the result. B3 Implementation in the Four Page Proposal and the Evaluator's B3 scoring use the section 3 tables.

**Blocked by:** 12: Management and Implementation in Part B section 3, part 2, 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Status:** ready-for-agent

- [ ] Test (recorded LLM response): the Action fills every section 3 table and the Planner checks run on it
- [ ] Test: invalid model output -> LLMOutputError shown to the user
- [ ] B3 Implementation drafts name the section 3 work packages and deliverables
