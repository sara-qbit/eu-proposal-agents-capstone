---
type: workflow
title: Startup Matching and Follow-up
description: How an account-owned Startup Profile drives guarded call matching and CORDIS-based organisation discovery, outreach drafts, saved results, follow-up badges, and Workspace creation from an eligible call.
tags: [startups, matching, CORDIS, follow-up, workspace]
verified:
  - by: openwiki/0.9.0
    at: 2026-12-10T12:40:11.696Z
sources:
  - id: openwiki-source-cc35cae79a8a25324d90eee8
    resource: repo://backend/src/app/agents/startup_matches.py
  - id: openwiki-source-6edfb2e2aa63dabe9a076793
    resource: repo://backend/src/app/agents/startup_outreach.py
  - id: openwiki-source-5171b751f1a29282637e119c
    resource: repo://backend/src/app/agents/startup_runs.py
  - id: openwiki-source-dd1589e29b5baccc38a895e2
    resource: repo://backend/src/app/api/startups.py
  - id: openwiki-source-f983cd52e211ccf4530a1249
    resource: repo://backend/src/app/clients/cordis.py
  - id: openwiki-source-1824be4d09b972079cc4b019
    resource: repo://backend/src/app/clients/openalex.py
  - id: openwiki-source-85526c1d693c21261a52df39
    resource: repo://backend/src/app/config.py
  - id: openwiki-source-a6e664d0583164291f666bc0
    resource: repo://backend/src/app/db/cordis.py
  - id: openwiki-source-5f5b5d674da5ea4076e7b870
    resource: repo://backend/src/app/db/database.py
  - id: openwiki-source-5eadff611e4405686296ded0
    resource: repo://backend/src/app/db/repositories.py
  - id: openwiki-source-95cb9d0fcb47ad2fb115e78a
    resource: repo://backend/src/app/db/startups.py
  - id: openwiki-source-b63d4596c5797ad2b716f3cf
    resource: repo://backend/src/app/domain/startup_follow_up.py
  - id: openwiki-source-66767a31780bc1b95fea583e
    resource: repo://backend/src/app/domain/startups.py
  - id: openwiki-source-5fad1869160eceb8a2fa9a55
    resource: repo://backend/tests/test_startup_follow_up.py
  - id: openwiki-source-2559ac7a0986deb6cc3324c0
    resource: repo://backend/tests/test_startup_matches.py
  - id: openwiki-source-695e4156cd7afccd61c8f5d5
    resource: repo://backend/tests/test_startup_outreach.py
  - id: openwiki-source-6e2f640ee5b06de9f1eb4013
    resource: repo://backend/tests/test_startups.py
  - id: openwiki-source-b9d08a671a5b74b63848bb9f
    resource: repo://frontend/src/views/StartupsView.tsx
generated: { by: "openwiki/0.9.0", at: "2026-12-10T12:40:11.696Z" }
---

# Startup Matching and Follow-up

The startup workflow is separate from a consortium Workspace until the user explicitly opens one from a call. A signed-in account owns one Startup Profile and its latest matching result, outreach draft, shortlist and visit markers. Matching discovers open or forthcoming Funding & Tenders Portal calls and organisations coordinating relevant CORDIS projects; it does not contact organisations. Outreach is a copyable AI draft, not an in-app message. The transition into the consortium workflow is a new, account-owned Workspace with a selected call.

## Request and result flow

```mermaid
sequenceDiagram
    actor User
    participant UI as Startups page
    participant API as Startup API
    participant DB as PostgreSQL
    participant Match as Match graph
    participant Sources as Portal and OpenAlex
    participant Model as Guard and LLM
    User->>UI: Open Startup Profile
    UI->>API: POST /api/startups/visit
    API->>DB: Load profile and roll visit markers
    API-->>UI: Profile, saved results, shortlist and new-call ids
    User->>UI: Save profile and request matches
    UI->>API: PUT /profile then POST /matches
    API->>DB: Load this account's profile and previous matches
    API->>Match: Run under account action limit
    Match->>Model: Check profile expertise and keywords
    Match->>Sources: Rank open calls and find CORDIS coordinators
    Match->>Model: Explain call fit only if guard checked
    API->>DB: Replace saved matches and stamp page visit
    API-->>UI: Matches and new-call ids
    User->>UI: Shortlist or draft outreach
    UI->>API: POST /shortlist or POST /outreach
    API->>DB: Save account-owned follow-up data
    User->>UI: Open Workspace from eligible call
    UI->>API: POST /workspace with call id
    API->>DB: Create Workspace and assign user as owner
    API-->>UI: Workspace
    UI->>User: Navigate to /eligibility
```

This sequence shows the account-scoped request flow from opening the page to matching and the optional Workspace handoff.

## Profile is the account-owned starting point

`/startups` renders the overview for signed-out visitors too, but the profile form and actions require sign-in. The backend routes are under `/api/startups`; `CurrentUser` supplies the account identity and each profile read/write is keyed by that identity. The `startup_profiles` row is unique by `user_id` and cascades with account deletion. No client-supplied profile id is used to access another user's data.

`PUT /api/startups/profile` validates and upserts the typed `StartupProfile`. It includes the startup's name, expertise, up to 15 de-duplicated keywords, country, team and financial figures, maturity, roles, grants and available time. The name is optional and presented as private to its owner. The server imposes field limits and returns field-specific validation messages; the frontend converts numeric fields before saving. A profile save does not itself launch matching. It also does not clear the latest matches or outreach: a user should explicitly find matches again or redraft after changing profile facts.

`GET /api/startups/options` and `/countries` are public, providing one source for profile limits, labels, roles, times, the outreach limit and country status. The saved-profile view adds an eligibility-at-a-glance result: EU SME status, country classification and action-type funding rates, plus first steps. These are pure domain rules, not an eligibility decision for a particular call. In particular, incomplete financial/team information can yield “check”; linked enterprises affect the real SME assessment, so the result is guidance.

## Find matches: guarded ranking and evidence

`POST /api/startups/matches` uses the authenticated user's saved profile and previous result. It refuses to run if the profile is missing or both expertise and keywords are empty. The LangGraph action performs these phases:

1. **Check the profile text.** The guard checks the free-text expertise and keywords before any matching. A refusal stops the action. If the LLM is unavailable, matching can continue in preview mode without AI explanations; if the safety check fails, the run fails closed for explanation and proceeds with ranking only.
2. **Rank current calls.** The action fetches Portal calls, persists their current representations and filters closed calls. If the Portal fails, it uses built-in example calls. When live calls and an available embedding service are present, semantic similarity is combined with keyword overlap; otherwise it ranks by keyword overlap. Only positive-scoring calls are returned, at most ten. A tool allowlist and per-run budget of eight constrain external requests; budget exhaustion is surfaced as a notice rather than silently implying every source was searched.
3. **Discover PM Organisations from CORDIS evidence.** Up to three profile-derived queries search OpenAlex's CORDIS award index. Duplicate projects are removed and single-beneficiary schemes such as ERC, MSCA and EIC Accelerator are excluded. Coordinators with matching projects are grouped and ranked by number of projects, then latest start year, with at most ten organisations and project evidence. Known public institution homepages may be added. The output contains organisations and project records, not investigators' names or contact details.
4. **Explain the ranked calls, if safe to do so.** If the guard checked the profile, one structured model call supplies fit explanations, possible startup roles and scope items. The scope items are retained only when they match text in the call's Scope or Expected Outcome; contact details are stripped from generated text. If the explanation call fails, the ranked calls remain usable. When a call still matches but the current run has no explanation, its previous explanation is preserved and a notice says so.

The ranking is a discovery aid, not an eligibility guarantee. Search quality depends on the profile and external data availability. Notices explain Portal, model, guard and tool-budget limitations. The latest complete result replaces the previous saved matches; a new result is returned with `new_calls` separately, rather than storing that transient badge list in the matches object.

### CORDIS evidence and contribution estimate

OpenAlex supplies matching award/project metadata and coordinator institutions; it is not used as a people-finding channel. The same matching consortium projects can support an indicative SME contribution figure. For that, the backend reads the locally imported CORDIS participant dataset in PostgreSQL, which contains participant SME flags and positive EU contributions. The displayed median and interquartile range are calculated over SME-partner contributions in the matching projects, not the project's total grant or a promise of funding to this startup. If participant data has not been loaded, there are no matching projects, or none record a positive SME contribution, the result explains why no figure is shown.

The import is an operational prerequisite for that estimate: `python -m app.import_cordis` downloads the official project-participant CSV archives and replaces the local participant rows. Those files are bulk data, updated monthly by the Commission; the matching request does not download them. Refreshing this data affects the estimate, not the call ranking or organisation evidence.

## Outreach is generated from saved matches, then reviewed by the user

`POST /api/startups/outreach` accepts a matching call id, selected PM Organisation names and an optional model. Both the call and organisations must be in this user's saved latest matches; names are de-duplicated and one to five organisations are accepted. The action requires an available LLM and runs a guard over the profile text, name and past grants; if the guard cannot check, the draft is refused.

A structured generation writes one pitch email per selected organisation and a Capability Statement for the chosen call. The server grounds call identity and profile facts in saved data, builds key facts such as country and SME status itself, removes contact data, bounds generated fields and ensures emails identify the call and startup role. Model emails for unselected organisations are discarded; missing emails produce a notice. The returned draft replaces the account's saved outreach, but an error before successful completion leaves the older saved draft intact. The UI offers copy controls and explicitly asks the startup to check the AI-generated text and send it themselves. No email is sent by the app.

## Shortlist and “new since your last visit”

The shortlist contains copies of matched calls and PM Organisations, not references that disappear when a later search replaces matches. A user can add only an item in their saved current matches; adding twice is idempotent. Removal works against the saved copy even after later matches omit it. The shortlist update locks the profile row in a transaction, preventing concurrent clicks from overwriting one another. Shortlist state is account-owned and is returned with the profile view.

Opening the signed-in page posts to `/api/startups/visit`. The first opening starts a visit with no new badges. A new visit begins only after at least one hour without opening the page; reloads and quick returns update the last-seen time but retain the same visit boundary. A call is marked new when its database `first_seen_at` is after that boundary. The database clock is used for both timestamps, and calls without a stored first-seen timestamp (such as offline examples) are not new. Finding matches also stamps a visit because the page is open, and returns the matching call ids new since the existing visit boundary. Thus “new” means newly first-seen in this application, not newly published by the Portal.

## Open a Workspace from a call

The UI offers this action on matching calls and shortlisted calls whose deadline has not passed. The API independently checks that the call id belongs to the account's current matches or shortlist and refuses a closed call. A missing or invalid ISO deadline is not treated as closed by the domain check; for a valid deadline, it remains open through that UTC deadline day and is closed from the following day.

On success, the route creates a new Workspace, sets its target and saved-call flag, makes the startup partner 1 and preserves the two default example partners. The startup partner's country status comes from the profile country; it is typed as `COMP` only when the profile's figures establish `not_sme`, otherwise as `SME` (including an unconfirmed “check” result). GEP is false. The new Workspace is saved and the current user is added as owner, so it becomes the newest Workspace; the frontend navigates to `/eligibility`. This is a one-way creation step, not a migration of the startup profile, matches or shortlist into the Workspace.

## Limits and operational behavior

`actions_per_hour` (default 30) sets the per-user hourly limit for account-owned agent actions such as `find_matches` and `draft_outreach`. Each run is counted when it starts, under a per-user/action database lock, so parallel requests cannot all pass the limit; a failed run still consumes a slot. The usage record is finalized with model and token/cost data after a successful graph run. Matching and outreach explicitly disable workspace tracing because these account-level actions have no Workspace and the profile has no “share traces” option.

When adding or changing this workflow, preserve its ownership and grounding boundaries: obtain the profile and saved state through the authenticated account; validate action choices against that account's saved matches; keep guard failures closed for model-generated text; and maintain truthful notices for fallbacks or missing evidence. The client is not the authority for deadlines, shortlist membership or Workspace creation.

## Focused tests

- `backend/tests/test_startups.py` covers profile validation and isolation, public options/countries, SME/country/funding rules and the profile view.
- `backend/tests/test_startup_matches.py` covers ranking, open-call filtering, CORDIS coordinator ranking, evidence and privacy, saved-result replacement, explanations, guard behavior, fallback and tool-budget notices, per-user limits and failed-run accounting.
- `backend/tests/test_startup_outreach.py` covers source grounding, selection limits, contact stripping, missing model output, guard/model failures, saved drafts and rate limits.
- `backend/tests/test_startup_follow_up.py` covers account-scoped shortlist persistence and edits, visit boundaries and badges, Workspace handoff, partner defaults and deadline rejection.

These focused tests exercise the HTTP API using recorded external responses, alongside pure domain-rule tests; they do not validate the live Portal, OpenAlex or LLM services.

## Related pages

- [Call Search and Eligibility](call-search-and-eligibility.md)
- [Workspace and Persistence](../concepts/workspace-and-persistence.md)
- [Agent Runtime](../architecture/agent-runtime.md)
- [External Data Sources](../integrations/external-data-sources.md)
- [Configuration and Runtime](../operations/configuration-and-runtime.md)
- [Validation Strategy](../testing/validation-strategy.md)
