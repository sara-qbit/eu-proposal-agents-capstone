# 16: EU Funding for Startups: page, overview and Startup Profile

**Spec:** `.scratch/capstone/spec.md`

**What to build:** An "EU Funding for Startups" page linked from the landing and Overview pages. It opens with the overview ("Are you a startup with deep expertise and skills in a specialised domain, and would you like to be part of a consortium in an EU-funded project?"), why consortia need startups, gains and costs, and the steps. A guided Startup Profile form (expertise, domain keywords, country, team size, founding year, optional TRL, possible roles, past grants, available time) saved to the account. Eligibility at a glance (pure rules): EU SME definition, funding rate per action type, Member State / Associated Country / Widening country, first step "register a PIC".

**Blocked by:** 07: Accounts and sign-in

**Status:** ready-for-agent

- [ ] Tests (pure rules): SME definition thresholds and country status
- [ ] Test: a profile is saved and returned only to its owner
- [ ] Playwright: open the page, fill the profile, see eligibility at a glance, reload and see the profile
