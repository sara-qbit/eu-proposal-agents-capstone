# 20: EU Funding for Startups: follow-up (extension)

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Save calls and PM Organisations to a shortlist; a "new since your last visit" badge on matching calls; "Open a Workspace from this call" creates a Workspace in the consortium app with the startup as first partner.

**Blocked by:** 17: EU Funding for Startups: "Find matches", 08: Roles and members

**Status:** done

- [x] Test: the shortlist is saved per account
- [x] Test: the badge shows only calls first seen after the last visit
- [x] Playwright: open a Workspace from a call and see the startup as partner 1 and the call selected

## Decisions (user, 2026-12-08)

- A visit starts when the page is opened after at least 1 hour without opening it; reloads keep the badges.
- The shortlist keeps saved copies until removed, even after newer matches leave an item out.
- The new Workspace keeps the two example partners; its name is "Startup name · call ID" ("My startup" without a name).

## Carried over (see `.scratch/capstone/carry-over.md`)

- No item was owned by or related to ticket 20. New: C65, C66.
