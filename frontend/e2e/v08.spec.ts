import { expect, freshEmail, PASSWORD, signedOutTest as test } from "./fixtures";

// Ticket 08: roles. The owner adds a second account as a viewer; the viewer reads every screen but
// cannot change anything or run an agent; promoted to editor, they can.
test("a viewer sees read-only screens until an owner makes them an editor", async ({ page, browser }) => {
  const ownerEmail = freshEmail();
  const viewerEmail = freshEmail();
  const register = async (request: typeof page.request, email: string) => {
    const resp = await request.post("/api/auth/register", {
      data: { email, password: PASSWORD, invite_code: process.env.E2E_INVITE_CODE || "" },
    });
    expect(resp.ok(), await resp.text()).toBeTruthy();
  };
  const viewerContext = await browser.newContext();
  const viewer = await viewerContext.newPage();
  await register(viewer.request, viewerEmail);
  await register(page.request, ownerEmail);

  // the owner names the Workspace and adds the viewer by email on the Members page
  await page.goto("/planning");
  await page.getByText("📁 Workspace 1").click();
  await page.getByLabel("Workspace name", { exact: true }).fill("Shared plan");
  await page.getByRole("link", { name: "Members" }).click();
  await expect(page.getByRole("heading", { name: "Members" })).toBeVisible();
  await expect(page.getByRole("row", { name: `${ownerEmail} (you)` })).toBeVisible();
  await page.getByLabel("Email of an existing account").fill("nobody-" + viewerEmail);
  await page.getByRole("button", { name: "Add member" }).click();
  await expect(page.getByText("No account uses this email. Ask them to create an account first.")).toBeVisible();  // prettier-ignore
  await page.getByLabel("Email of an existing account").fill(viewerEmail);
  await page.getByRole("button", { name: "Add member" }).click();
  await expect(page.getByLabel(`Role of ${viewerEmail}`)).toHaveValue("viewer");

  // the viewer opens the shared Workspace: a banner, and every field and agent button is disabled
  await viewer.goto("/planning");
  await expect(viewer.getByText("📁 Shared plan")).toBeVisible({ timeout: 15_000 });
  await expect(viewer.getByText("You are a viewer: you can read this Workspace but not change it")).toBeVisible();  // prettier-ignore
  // tabs still work
  await viewer.getByRole("button", { name: "Scientific Excellence/Best Idea" }).click();
  await expect(viewer.getByRole("button", { name: "Scientific Excellence/Best Idea" })).toHaveAttribute("aria-pressed", "true");  // prettier-ignore
  await expect(viewer.getByLabel("2. Publications (one per line, title or DOI)")).toBeDisabled();
  await expect(viewer.getByRole("button", { name: "💡 Generate ideas" })).toBeDisabled();
  await viewer.goto("/eligibility");
  await expect(viewer.getByRole("button", { name: "+ Add partner" })).toBeDisabled();
  await viewer.goto("/search");
  await expect(viewer.getByRole("button", { name: /Search with Search Agent/ })).toBeDisabled();
  await viewer.getByText("📁 Shared plan").click();
  await expect(viewer.getByLabel("Workspace name", { exact: true })).toBeDisabled();
  // the Members page: roles as text, no adding, but they may leave
  await viewer.getByRole("link", { name: "Members" }).click();
  await expect(viewer.getByRole("row", { name: `${viewerEmail} (you) viewer` })).toBeVisible();
  await expect(viewer.getByRole("button", { name: "Add member" })).toHaveCount(0);
  await expect(viewer.getByRole("button", { name: "Leave this Workspace" })).toBeVisible();
  // and the API refuses a write with a clear message
  const ws = (await (await viewer.request.get("/api/workspaces")).json())[0];
  const refused = await viewer.request.patch(`/api/workspaces/${ws.id}`, { data: { name: "Mine" } });
  expect(refused.status()).toBe(403);
  expect((await refused.json()).message).toBe("Viewers can read this Workspace but cannot change it or run agent Actions.");  // prettier-ignore

  // the owner makes them an editor: after a reload they can change the Workspace
  await page.getByLabel(`Role of ${viewerEmail}`).selectOption("editor");
  await expect(page.getByLabel(`Role of ${viewerEmail}`)).toHaveValue("editor");
  await viewer.goto("/planning");
  await expect(viewer.getByText("📁 Shared plan")).toBeVisible({ timeout: 15_000 });
  await expect(viewer.getByText("You are a viewer", { exact: false })).toHaveCount(0);
  await viewer.getByRole("button", { name: "Scientific Excellence/Best Idea" }).click();
  await expect(viewer.getByLabel("2. Publications (one per line, title or DOI)")).toBeEnabled();
  await viewerContext.close();
});
