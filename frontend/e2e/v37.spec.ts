import { expect, signedOutTest, test } from "./fixtures";

// Ticket 26 (C33): on the public demo registration needs the invite code, also for a partner
// invited by share link. The guest is told to ask the owner for it, and the owner is told to send
// it with the link. The site's answer "an invite code is needed" is recorded here.
const INVITE_NEEDED = { status: 200, contentType: "application/json", body: '{"invite_required": true}' };  // prettier-ignore

signedOutTest("a guest opening a share link is told the owner also sends the invite code", async ({ page }) => {
  await page.route("**/api/auth/config", (route) => route.fulfill(INVITE_NEEDED));
  await page.goto("/join#recorded-token-that-is-never-sent");
  await expect(page.getByText("You were invited to a shared Workspace. Sign in, or create an account, to join it.")).toBeVisible();  // prettier-ignore
  await page.getByRole("button", { name: "Create one" }).click();
  await expect(page.getByText("Ask the Workspace owner who sent you this link for the invite code.")).toBeVisible();  // prettier-ignore
});

test("an owner is reminded to send the invite code with a share link", async ({ page }) => {
  await page.route("**/api/auth/config", (route) => route.fulfill(INVITE_NEEDED));
  await page.goto("/planning");
  await page.getByText("📁 Workspace 1").click();
  await page.getByRole("link", { name: "Members" }).click();
  await expect(page.getByRole("heading", { name: "Share links" })).toBeVisible();
  await expect(page.getByText("Creating an account on this site needs an invite code: send it together with the link to partners who have no account yet.")).toBeVisible();  // prettier-ignore
});
