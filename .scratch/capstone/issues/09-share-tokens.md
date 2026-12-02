# 09: Share tokens

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Replaces the share-link button. An owner creates a share link with a role and an expiry; the token is random, shown once, stored hashed, and scoped to one Workspace and role. The owner sees and revokes links. Opening a valid link while signed in adds a membership with that role.

**Blocked by:** 08: Roles and members

**Status:** ready-for-agent

- [ ] Test: expired or revoked tokens are refused
- [ ] Test: a token never grants more than its role, nor access to another Workspace
- [ ] Test: tokens are stored only hashed
- [ ] Playwright: owner shares as viewer, a second user joins and is read-only, owner revokes
