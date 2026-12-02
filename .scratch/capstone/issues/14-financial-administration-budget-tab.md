# 14: Financial Administration/Budget tab

**Spec:** `.scratch/capstone/spec.md`

**What to build:** The tab replaces "coming soon". Per partner: monthly personnel rate (personnel = person-months from 3.1f x rate), subcontracting and purchase costs from section 3, other costs, indirect costs at 25% of personnel + purchase + other (not subcontracting), funding rate from programme, action type and legal status; administrative data (PIC, legal entity type, SME, non-profit, country). Per-partner and consortium totals (total costs, EU contribution, own contribution), the check against the call's budget per project, and warnings (effort vs personnel, unbalanced shares). The budget planner moves here from Funding Rules; closed H2020 calls show "no budget planning".

**Blocked by:** 12: Management and Implementation in Part B section 3, part 2

**Status:** ready-for-agent

- [ ] Tests (pure rules): RIA 100%, IA for-profit 70% and non-profit 100%, indirect excludes subcontracting, Digital Europe and CEF rates from the rules table
- [ ] Test: totals and call-budget check through the API
- [ ] Test: old Workspace cost data migrated
- [ ] Playwright: enter a rate, see personnel and totals update, see the call check

## Carried over (see `.scratch/capstone/carry-over.md`)

- [ ] C11: one `loadCall(ws, model)` helper and a `CallOption` type, used by Eligibility, drafts, planning and the budget tab
