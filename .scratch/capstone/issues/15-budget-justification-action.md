# 15: Budget justification Action

**Spec:** `.scratch/capstone/spec.md`

**What to build:** The Project Manager agent drafts a budget justification (one per main cost item, per work package) in structured output, editable by the user. The Pager-Proposal costs part reads the new budget.

**Blocked by:** 14: Financial Administration/Budget tab, 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Status:** done

- [x] Test (recorded LLM response): the justification covers each partner's main cost items
- [x] Test: the Pager-Proposal costs part uses the new totals
- [x] Playwright (v29): each cost item with its amount, an edited text and work package kept after a reload

## Decisions taken with the user (2026-12-07)

- One main cost item = one partner x one cost category of the form (A personnel, B subcontracting, C.1 travel, C.2 equipment, C.3 other goods, D other), with the work packages it serves (personnel: from table 3.1f).
- The amounts are always read from the budget; the agent writes only the text and the work packages.
- Shown as "5 – Budget justification" at the end of the 🧾 tab, with the "Draft budget justification" button. A skipped or new cost item is an empty editable row, and the budget names it in a warning.
- The Pager's part 8 keeps its totals line and adds a "Main costs" line, largest category first.

## Carried over (see `.scratch/capstone/carry-over.md`)

- [x] C17 (related, owner 17): checked; the new Action adds no guard name or text cap.
- New: C48 (solved here), C49 and C50 (owner 21).
