# 07: Accounts and sign-in

**Spec:** `.scratch/capstone/spec.md`

**What to build:** Users register with email, password and an invite code from the settings (may be empty locally), sign in and out, and stay signed in through an httpOnly SameSite session cookie. A Workspace belongs to its creator (owner membership). Every Workspace route checks membership. The Workspace ID is no longer a credential: old ?ws= links show "please sign in". Sign-in and register screens in the app's design.

**Blocked by:** None (can start immediately)

**Status:** done

- [x] Test: registering without a valid invite code is refused
- [x] Test: passwords are stored only as an adaptive hash
- [x] Test: a non-member gets 403 on read, write and Actions of a Workspace
- [x] Test: signed-out requests get 401
- [x] Playwright: register, sign in, create a Workspace, sign out, sign back in and see it

## Decisions (user, 2026-12-03)

- Passwords: Argon2id (argon2-cffi), at least 12 characters, at most 128.
- Sessions: random token in an httpOnly SameSite=Lax cookie; only its hash in a `sessions` table; sign-out deletes it; 14 days.
- After sign-in the most recently opened Workspace opens (one is created if none). A header menu lists the user's Workspaces and has "New workspace", which asks for a name (default "Workspace N"); Workspaces can be renamed.
- Workspaces from before accounts have no member and stay closed.
- The browser calls the backend through a Next.js proxy (`/api/*`), so the cookie is first-party.
- All app pages need sign-in.
- Playwright: every journey registers its own fresh user.
- Texts: "Sign in" / "Sign in to open your Workspaces." / "No account yet? Create one" / "The email or password is wrong."; "Create an account" / "Password (at least 12 characters)" / "Invite code" (only shown when one is set) / "Ask the demo operator for the invite code." / "Create account" / "Already have an account? Sign in"; errors "This invite code is not valid.", "This account could not be created." (generic, no email enumeration), "The password needs at least 12 characters.", "Enter a valid email address."; old link: "Workspace links no longer open a Workspace. Please sign in. The owner can add you as a member."; API 401 "Please sign in.", 403 "You are not a member of this Workspace."; header "you@example.com · Sign out".
- Test seams: the HTTP API; the stored users row (hash only); one Playwright journey.
- Review follow-ups (user, 2026-12-03): a signed-in `?ws=` link is ignored (stripped, the latest Workspace opens); one password message "The password needs 12 to 128 characters."; sign-out saves first, asks "Some edits are not saved yet. Sign out anyway?" when edits still fail, then clears this app's browser storage; the Share button is removed until 09; rate limit and secure cookie go to 26 (C25, C26); the lost-update race to 08 (C24).
