# 07: Accounts and sign-in

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Users register with email, password and an invite code from the settings (may be empty locally), sign in and out, and stay signed in through an httpOnly SameSite session cookie. A Workspace belongs to its creator (owner membership). Every Workspace route checks membership. The Workspace ID is no longer a credential: old ?ws= links show "please sign in". Sign-in and register screens in the app's design.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] Test: registering without a valid invite code is refused
- [ ] Test: passwords are stored only as an adaptive hash
- [ ] Test: a non-member gets 403 on read, write and Actions of a Workspace
- [ ] Test: signed-out requests get 401
- [ ] Playwright: register, sign in, create a Workspace, sign out, sign back in and see it
