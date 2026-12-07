import { expect, test } from "./fixtures";

// User request (2026-12-07): saved calls are listed on Search; "Proceed" checks a call on
// Eligibility Criteria without changing the Workspace; Save there sets the call and the
// Workspace's name. Full-Proposal is gone. Uses the example call c1 (no Portal, no LLM needed).
const TITLE = "AI-driven grid flexibility for renewable-heavy regions";

test("save a call, proceed with it, then save it with the Workspace's name", async ({ page }) => {
  await page.goto("/"); // a new account's first Workspace is made when the app opens
  await expect(page.getByText("📁 Workspace 1")).toBeVisible({ timeout: 15_000 });
  const list = await page.request.get("/api/workspaces");
  expect(list.ok(), await list.text()).toBeTruthy();
  const wsId = (await list.json())[0].id as string;
  const saved = await page.request.patch(`/api/workspaces/${wsId}`, { data: { saved: { c1: true } } });
  expect(saved.ok(), await saved.text()).toBeTruthy();

  await page.goto("/search");
  await expect(page.getByRole("navigation", { name: "Main" }).getByText("Full-Proposal")).toHaveCount(0);
  const savedList = page.getByRole("region", { name: "Saved calls" });
  await expect(savedList.getByRole("heading", { name: "Saved calls (1)" })).toBeVisible();
  await expect(savedList.getByText(TITLE)).toBeVisible();
  await savedList.getByRole("button", { name: `Proceed with ${TITLE}` }).click();

  // the call is checked, but the Workspace keeps its call until Save
  await expect(page).toHaveURL(/eligibility\?call=c1/);
  await expect(page.getByText(`To continue with “${TITLE}”, give the Workspace a name and click Save.`)).toBeVisible({ timeout: 30_000 });  // prettier-ignore
  const ws = await (await page.request.get(`/api/workspaces/${wsId}`)).json();
  expect(ws.target).toBe("gen-RIA");

  // a name is required
  const form = page.getByRole("form", { name: "Save this call" });
  const name = form.getByLabel("Workspace name", { exact: true });
  await name.fill("");
  await form.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("Give the Workspace a name.")).toBeVisible();
  await name.fill("Grid pilot");
  await form.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText(`Saved: this Workspace works on “${TITLE}”.`)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("📁 Grid pilot")).toBeVisible();

  // after a reload the Workspace's call is the saved one
  await page.goto("/eligibility");
  await expect(page.getByLabel("Check against")).toHaveValue("c1");

  // Remove takes it off the saved list
  await page.goto("/search");
  await savedList.getByRole("button", { name: `Remove ${TITLE} from saved calls` }).click();
  await expect(savedList.getByText("No saved calls yet. Click Save on a call below to keep it here.")).toBeVisible();  // prettier-ignore
});

// User request (2026-12-07): a Save button at the bottom of Search, Planning & Preparation,
// Pager-Proposal and Four Page Proposal; autosave stays on, Save confirms.
test("each working page has a Save button that confirms", async ({ page }) => {
  for (const path of ["/search", "/planning", "/pager", "/four-page"]) {
    await page.goto(path);
    const save = page.getByRole("button", { name: "Save", exact: true }).last();
    await expect(save).toBeVisible({ timeout: 30_000 });
    await save.click();
    await expect(page.getByText("✓ All changes saved")).toBeVisible({ timeout: 15_000 });
  }
});

// User request (2026-12-07): an owner deletes a Workspace from the 📁 menu.
test("an owner deletes a named Workspace from the Workspace menu", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("📁 Workspace 1")).toBeVisible({ timeout: 15_000 });
  const made = await page.request.post("/api/workspaces", { data: { name: "Spare pilot" } });
  expect(made.ok(), await made.text()).toBeTruthy();
  await page.reload(); // the newest Workspace opens
  await page.getByText("📁 Spare pilot").click();
  await expect(page.getByRole("button", { name: "Delete Workspace 1" })).toBeVisible();
  page.once("dialog", (d) => d.accept());
  await page.getByRole("button", { name: "Delete Spare pilot" }).click();
  await expect(page.getByText("📁 Workspace 1")).toBeVisible({ timeout: 15_000 });
  await page.getByText("📁 Workspace 1").click();
  await expect(page.getByRole("button", { name: "Delete Spare pilot" })).toHaveCount(0);
});
