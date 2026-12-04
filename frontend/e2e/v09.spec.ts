import { expect, freshEmail, PASSWORD, signedOutTest as test } from "./fixtures";

// Ticket 09: share links. The owner makes a viewer link; a second user, signed out, opens it,
// creates an account and joins read-only. The owner revokes the link: it no longer works.
test("an owner shares as viewer, a second user joins read-only, the owner revokes", async ({ page, browser }) => {
  const ownerEmail = freshEmail();
  const guestEmail = freshEmail();
  const invite = process.env.E2E_INVITE_CODE || "";
  const resp = await page.request.post("/api/auth/register", {
    data: { email: ownerEmail, password: PASSWORD, invite_code: invite },
  });
  expect(resp.ok(), await resp.text()).toBeTruthy();

  // the owner names the Workspace and makes a viewer link on the Members page
  await page.goto("/planning");
  await page.getByText("📁 Workspace 1").click();
  await page.getByLabel("Workspace name", { exact: true }).fill("Shared by link");
  await page.getByRole("link", { name: "Members" }).click();
  await expect(page.getByRole("heading", { name: "Share links" })).toBeVisible();
  await expect(page.getByText("No share links yet.")).toBeVisible();
  await expect(page.getByLabel("Share link expiry")).toHaveValue("7");
  await expect(page.getByLabel("Share link role").locator("option")).toHaveText(["viewer", "editor"]);
  await page.getByRole("button", { name: "Create share link" }).click();
  await expect(page.getByText("New viewer link. Copy it now: it is shown only once.")).toBeVisible();
  const url = await page.getByLabel("New share link").inputValue();
  expect(url).toMatch(/\/join#[\w-]{40,}$/);
  await expect(page.getByRole("row", { name: /^viewer link, active until/ })).toBeVisible();

  // a second user opens the link signed out, creates an account, and lands in the Workspace
  const guestContext = await browser.newContext();
  const guest = await guestContext.newPage();
  await guest.goto(url);
  await expect(guest.getByText("You were invited to a shared Workspace. Sign in, or create an account, to join it.")).toBeVisible();  // prettier-ignore
  await guest.getByRole("button", { name: "Create one" }).click();
  await guest.getByLabel("Email").fill(guestEmail);
  await guest.getByLabel("Password (at least 12 characters)").fill(PASSWORD);
  const inviteField = guest.getByLabel("Invite code");
  if (await inviteField.isVisible()) await inviteField.fill(invite);
  await guest.getByRole("button", { name: "Create account" }).click();
  await expect(guest.getByText("📁 Shared by link")).toBeVisible({ timeout: 15_000 });
  expect(new URL(guest.url()).hash).toBe(""); // the token left the address bar
  await expect(guest.getByText("You are a viewer: you can read this Workspace but not change it")).toBeVisible();  // prettier-ignore
  await guest.goto("/planning");
  await guest.getByRole("button", { name: "Scientific Excellence/Best Idea" }).click();
  await expect(guest.getByLabel("2. Publications (one per line, title or DOI)")).toBeDisabled();
  await guest.getByText("📁 Shared by link").click();
  await expect(guest.getByText("Your role: viewer")).toBeVisible();
  // a viewer sees no share links
  await guest.getByRole("link", { name: "Members" }).click();
  await expect(guest.getByRole("row", { name: `${guestEmail} (you) viewer` })).toBeVisible();
  await expect(guest.getByRole("heading", { name: "Share links" })).toHaveCount(0);

  // the owner sees the guest and revokes the link
  await page.reload();
  await expect(page.getByLabel(`Role of ${guestEmail}`)).toHaveValue("viewer");
  await page.getByRole("button", { name: "Revoke viewer link" }).click();
  await expect(page.getByRole("row", { name: "viewer link, revoked" })).toBeVisible();

  // the revoked link no longer works, also for someone new
  const thirdContext = await browser.newContext();
  const third = await thirdContext.newPage();
  const registered = await third.request.post("/api/auth/register", {
    data: { email: freshEmail(), password: PASSWORD, invite_code: invite },
  });
  expect(registered.ok(), await registered.text()).toBeTruthy();
  await third.goto(url);
  await expect(third.getByText("This share link is not valid. It may have expired or been revoked.")).toBeVisible({ timeout: 15_000 });  // prettier-ignore
  await expect(third.getByRole("button", { name: "Retry" })).toHaveCount(0);
  await expect(third.getByText("📁 Shared by link")).toHaveCount(0);
  await guestContext.close();
  await thirdContext.close();
});

// C28: a role changed by an owner shows without a reload, as soon as the member comes back to the tab
test("a promoted viewer can edit without reloading the page", async ({ page, browser }) => {
  const invite = process.env.E2E_INVITE_CODE || "";
  const guestEmail = freshEmail();
  for (const [request, email] of [[page.request, freshEmail()]] as const) {
    const r = await request.post("/api/auth/register", { data: { email, password: PASSWORD, invite_code: invite } });  // prettier-ignore
    expect(r.ok(), await r.text()).toBeTruthy();
  }
  const ws = (await (await page.request.get("/api/workspaces")).json()) as { id: string }[];
  const wsId = ws.length ? ws[0].id : (await (await page.request.post("/api/workspaces", { data: {} })).json()).id;  // prettier-ignore
  const link = await (await page.request.post(`/api/workspaces/${wsId}/share-links`, { data: { role: "viewer", days: 1 } })).json();  // prettier-ignore

  const guestContext = await browser.newContext();
  const guest = await guestContext.newPage();
  const r = await guest.request.post("/api/auth/register", { data: { email: guestEmail, password: PASSWORD, invite_code: invite } });  // prettier-ignore
  expect(r.ok(), await r.text()).toBeTruthy();
  await guest.goto(`/join#${link.token}`);
  await expect(guest.getByText("You are a viewer", { exact: false })).toBeVisible({ timeout: 15_000 });

  // the owner makes the guest an editor; the guest's open page follows when they come back to it
  const members = await (await page.request.get(`/api/workspaces/${wsId}/members`)).json();
  const guestId = members.members.find((m: { email: string }) => m.email === guestEmail).user_id;
  const changed = await page.request.patch(`/api/workspaces/${wsId}/members/${guestId}`, { data: { role: "editor" } });  // prettier-ignore
  expect(changed.ok()).toBeTruthy();
  await guest.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(guest.getByText("You are a viewer", { exact: false })).toHaveCount(0);
  await guestContext.close();
});
