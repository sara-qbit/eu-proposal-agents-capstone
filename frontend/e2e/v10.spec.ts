import {
  expect,
  freshEmail,
  PASSWORD,
  signedOutTest as test,
} from "./fixtures";

// Ticket 10: privacy. Tracing is off until the owner turns it on; an editor sees the setting
// but cannot change it. The owner deletes the Workspace: it is gone for every member.
test("an owner turns tracing on, an editor cannot, the owner deletes the Workspace", async ({
  page,
  browser,
}) => {
  const ownerEmail = freshEmail();
  const invite = process.env.E2E_INVITE_CODE || "";
  const resp = await page.request.post("/api/auth/register", {
    data: { email: ownerEmail, password: PASSWORD, invite_code: invite },
  });
  expect(resp.ok(), await resp.text()).toBeTruthy();

  await page.goto("/planning");
  await page.getByText("📁 Workspace 1").click();
  await page
    .getByLabel("Workspace name", { exact: true })
    .fill("Private pilot");
  await page.getByRole("link", { name: "Members" }).click();
  const tracing = page.getByLabel("Share traces with LangSmith");
  await expect(tracing).not.toBeChecked();
  await expect(tracing).toBeEnabled();
  await tracing.click(); // the box follows the saved setting once the backend answers
  await expect(tracing).toBeChecked();
  await page.reload();
  await expect(page.getByLabel("Share traces with LangSmith")).toBeChecked();

  // an editor joins by link: sees the setting, cannot change it, cannot delete
  await page.getByLabel("Share link role").selectOption("editor");
  await page.getByRole("button", { name: "Create share link" }).click();
  const url = await page.getByLabel("New share link").inputValue();
  const editorContext = await browser.newContext();
  const editor = await editorContext.newPage();
  const reg = await editor.request.post("/api/auth/register", {
    data: { email: freshEmail(), password: PASSWORD, invite_code: invite },
  });
  expect(reg.ok(), await reg.text()).toBeTruthy();
  await editor.goto(url);
  await expect(editor.getByText("📁 Private pilot")).toBeVisible({
    timeout: 15_000,
  });
  await editor.goto("/members");
  await expect(editor.getByLabel("Share traces with LangSmith")).toBeChecked();
  await expect(editor.getByLabel("Share traces with LangSmith")).toBeDisabled();
  await expect(
    editor.getByText("Only an owner can change this."),
  ).toBeVisible();
  await expect(
    editor.getByRole("button", { name: "Delete this Workspace" }),
  ).toHaveCount(0);

  // the owner deletes it; the browser asks first
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Delete this Workspace" }).click();
  await page.waitForURL((u) => u.pathname === "/");
  await expect(page.getByText("📁 Private pilot")).toHaveCount(0);
  await editor.reload();
  await expect(editor.getByText("📁 Private pilot")).toHaveCount(0);
  await editorContext.close();
});
