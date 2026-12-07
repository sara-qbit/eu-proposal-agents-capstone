# 16: EU Funding for Startups: page, overview and Startup Profile

**Spec:** `.scratch/capstone/spec.md`

**What to build:** An "EU Funding for Startups" page linked from the landing and Overview pages. It opens with the overview ("Are you a startup with deep expertise and skills in a specialised domain, and would you like to be part of a consortium in an EU-funded project?"), why consortia need startups, gains and costs, and the steps. A guided Startup Profile form (expertise, domain keywords, country, team size, founding year, optional TRL, possible roles, past grants, available time) saved to the account. Eligibility at a glance (pure rules): EU SME definition, funding rate per action type, Member State / Associated Country / Widening country, first step "register a PIC".

**Blocked by:** 07: Accounts and sign-in

**Status:** done

- [x] Tests (pure rules): SME definition thresholds and country status (`backend/tests/test_startups.py`)
- [x] Test: a profile is saved and returned only to its owner (and 401 signed out; a wrong field refused with its own message)
- [x] Playwright (v30): open the page, fill the profile, see eligibility at a glance, reload and see the profile; signed out, the overview is readable

## Review fixes

- A missing financial figure never rules a startup out: the SME check gives only what is sure, or "to confirm".
- New Zealand, Canada and the Republic of Korea are Pillar II only; the page links to the Portal's list of associated countries.
- Amounts are parsed strictly ("1,5" is refused, "900.000" is 900000); a reload or Retry never overwrites edits;
  the "Another country" field no longer vanishes while typing; keyword limits are checked in the browser.

## Decisions taken with the user (2026-12-07)

- The Startup Profile has two extra optional fields, annual turnover and balance-sheet total, for the EU SME
  definition. Without them, eligibility at a glance says the SME status is to confirm and names what is missing.
- The page (`/startups`) is readable signed out: overview, gains and costs, steps; the profile asks to sign in, with
  the sign-in box beside it. Signed in, the profile is saved to the account.
- Linked from the Overview (also the signed-out landing page) and as "EU Funding for Startups" at the end of the main menu.

## Carried over (see `.scratch/capstone/carry-over.md`)

- No item is owned by 16. C35 (related, owner 27): the OpenWiki pages must describe the new page at submission; nothing to do here.
- New: C51 (owner 27), C52 and C53 (owner 21), C54 (owner 19).
