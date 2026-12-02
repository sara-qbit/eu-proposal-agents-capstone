# 08: Roles and members

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Per-Workspace roles owner, editor and viewer, enforced on every route: a viewer reads, an editor also writes and runs Actions, an owner also manages members. Members screen to see members and change or remove them.

**Blocked by:** 07: Accounts and sign-in

**Status:** ready-for-agent

- [ ] Test: a viewer cannot write or run an Action (403 with a clear message)
- [ ] Test: only an owner can change roles; the last owner cannot be removed
- [ ] Playwright: a viewer sees read-only screens
