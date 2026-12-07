# 17: EU Funding for Startups: "Find matches"

**Spec:** `.scratch/capstone/spec.md`

**What to build:** A "Find matches" Action (its own graph): rank open calls by the profile with the call embeddings and hybrid search; find matching CORDIS Projects via OpenAlex filters and rank their coordinators as PM Organisations (number and recency of matching coordinated projects); one structured LLM call gives, per call, why it fits, the role the startup could play and the Scope items it answers. Calls show the deadline countdown and budget per project. PM Organisations show the evidence, public CORDIS or website links and the "suggestions only, not affiliated" disclaimer; no personal contact data. Results saved with the profile. Tool allowlist and budget apply.

**Blocked by:** 16: EU Funding for Startups: page, overview and Startup Profile, 02: Guard fails closed, tool allowlist and tool budget enforced in code

**Status:** done

- [x] Test (recorded responses): only open calls; each has why it fits, role and Scope items
- [x] Test: PM Organisations are ranked by matching coordinated projects and carry links and the disclaimer
- [x] Test: no person names or contact details in the output
- [x] Playwright: find matches from a saved profile

## Carried over (see `.scratch/capstone/carry-over.md`)

- [x] C17: the guard policy lives on the pipeline definition; text caps are on the models (`capped`, checked on edits only)
- [x] C29 (owner 17): a viewer's reads extract only with the default model
