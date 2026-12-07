import { expect, freshEmail, PASSWORD, signedOutTest as test } from "./fixtures";

// Ticket 07: accounts and sign-in. The session is an httpOnly cookie through the /api proxy.
test("register, sign in, create a Workspace, sign out, sign back in and see it", async ({ page }) => {
  const email = freshEmail();
  const signIn = async (password: string) => {
    await page.getByLabel("Email").fill(email);
    await page.getByLabel("Password", { exact: true }).fill(password);
    await page.getByRole("button", { name: "Sign in", exact: true }).click();
  };
  const signOut = async () => {
    await page.getByRole("button", { name: "Sign out" }).click();
    await expect(page.getByText("Sign in to open your Workspaces.")).toBeVisible();
  };

  // an old ?ws= link no longer opens anything: it asks to sign in
  await page.goto("/planning?ws=0123456789ab");
  await expect(page.getByText("Workspace links no longer open a Workspace. Please sign in.", { exact: false })).toBeVisible();  // prettier-ignore

  // register
  await page.getByRole("button", { name: "Create one" }).click();
  await expect(page.getByRole("heading", { name: "Create an account" })).toBeVisible();
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Password (at least 12 characters)").fill(PASSWORD);
  const invite = page.getByLabel("Invite code");
  if (await invite.isVisible()) await invite.fill(process.env.E2E_INVITE_CODE || "");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText(email)).toBeVisible({ timeout: 15_000 }); // Argon2 is slow on purpose
  await expect(page.getByText("📁 Workspace 1")).toBeVisible();
  await signOut();

  // a wrong password is refused; the right one signs in
  await signIn("not the password");
  await expect(page.getByText("The email or password is wrong.")).toBeVisible();
  await signIn(PASSWORD);
  await expect(page.getByText(email)).toBeVisible({ timeout: 15_000 }); // Argon2 is slow on purpose

  // create a named Workspace and give it some work
  await page.getByText("📁 Workspace 1").click();
  await page.getByLabel("New workspace name").fill("Wind pilots");
  // the app reloads the page with the new Workspace: wait for that load, as page.goto would
  await Promise.all([page.waitForEvent("load"), page.getByRole("button", { name: "New workspace" }).click()]);  // prettier-ignore
  await expect(page.getByText("📁 Wind pilots")).toBeVisible();
  await page.getByText("📁 Wind pilots").click();
  await expect(page.getByRole("button", { name: "Workspace 1", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Wind pilots", exact: true })).toHaveAttribute("aria-current", "true");  // prettier-ignore

  // signed out, the API refuses the Workspace; signed back in, it opens again
  await signOut();
  expect((await page.request.get("/api/workspaces")).status()).toBe(401);
  await signIn(PASSWORD);
  await expect(page.getByText("📁 Wind pilots")).toBeVisible();
});
