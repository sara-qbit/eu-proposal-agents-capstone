import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// Ticket 11: Management and Implementation in Part B section 3, part 1. The work package
// descriptions (3.1b), deliverables (3.1c) and milestones (3.1d) are edited, autosaved and
// come back after a reload; a refused table edit names its table, row and column (C8); a
// browser that refuses storage says a reload loses unsaved edits (C23).
const api = "/api";

async function openManagement(page: Page) {
  await page.goto("/planning");
  await page.getByRole("button", { name: /Management and Implementation/ }).first().click();
}

async function savedPlan(page: Page, id: string) {
  return (await (await page.request.get(`${api}/workspaces/${id}/agent-data`)).json()).work_plan;
}

test("each section 3 table is edited, autosaved and shown again after a reload", async ({ page, request }) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  await openManagement(page);

  // 3.1b
  await page.getByLabel("WP1 Objectives", { exact: true }).fill("Coordinate the project");
  await page.getByLabel("WP1 Description of work (tasks)", { exact: true }).fill("T1.1 Meetings");
  await page.getByLabel("WP1 Role of partners", { exact: true }).fill("Partner 1 leads");
  // 3.1c
  await page.getByRole("button", { name: "+ Add deliverable" }).click();
  await page.getByLabel("Deliverable 1 name", { exact: true }).fill("Project handbook");
  await page.getByLabel("Deliverable 1 work package", { exact: true }).selectOption("WP2");
  await page.getByLabel("Deliverable 1 type", { exact: true }).selectOption("DATA");
  await page.getByLabel("Deliverable 1 dissemination level", { exact: true }).selectOption("SEN");
  await page.getByLabel("Deliverable 1 due month", { exact: true }).fill("6");
  // 3.1d
  await page.getByRole("button", { name: "+ Add milestone" }).click();
  await page.getByLabel("Milestone 1 name", { exact: true }).fill("Kick-off");
  await page.getByLabel("Milestone 1 in WP2", { exact: true }).check();
  await page.getByLabel("Milestone 1 due month", { exact: true }).fill("1");
  await page.getByLabel("Milestone 1 means of verification", { exact: true }).fill("Minutes");

  await expect
    .poll(async () => {
      const plan = await savedPlan(page, ws.id);
      return [plan?.descriptions?.WP1?.partner_roles, plan?.deliverables?.[0]?.due_month, plan?.milestones?.[0]?.verification];  // prettier-ignore
    })
    .toEqual(["Partner 1 leads", 6, "Minutes"]);
  const plan = await savedPlan(page, ws.id);
  expect(plan.deliverables[0]).toMatchObject({ name: "Project handbook", wp: "WP2", type: "DATA", dissemination: "SEN" });  // prettier-ignore
  expect(plan.milestones[0].wps).toEqual(["WP1", "WP2"]);

  await page.reload();
  await page.getByRole("button", { name: /Management and Implementation/ }).first().click();
  await expect(page.getByLabel("WP1 Objectives", { exact: true })).toHaveValue("Coordinate the project");
  await expect(page.getByLabel("WP1 Description of work (tasks)", { exact: true })).toHaveValue("T1.1 Meetings");
  await expect(page.getByLabel("Deliverable 1 name", { exact: true })).toHaveValue("Project handbook");
  await expect(page.getByLabel("Deliverable 1 work package", { exact: true })).toHaveValue("WP2");
  await expect(page.getByLabel("Deliverable 1 due month", { exact: true })).toHaveValue("6");
  await expect(page.getByLabel("Milestone 1 name", { exact: true })).toHaveValue("Kick-off");
  await expect(page.getByLabel("Milestone 1 in WP2", { exact: true })).toBeChecked();
  await expect(page.getByLabel("Milestone 1 means of verification", { exact: true })).toHaveValue("Minutes");

  // removing WP1: its rows lose their link and WP2's rows move up to WP1
  await page.getByRole("button", { name: "Remove WP1" }).click();
  await expect(page.getByLabel("Deliverable 1 work package", { exact: true })).toHaveValue("WP1");
  await expect(page.getByLabel("Milestone 1 in WP1", { exact: true })).toBeChecked();
  await expect.poll(async () => (await savedPlan(page, ws.id))?.milestones?.[0]?.wps).toEqual(["WP1"]);
});

test("a refused table edit names its table, row and column", async ({ page, request }) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  await openManagement(page);
  await page.getByRole("button", { name: "+ Add deliverable" }).click();
  await page.getByRole("button", { name: "+ Add deliverable" }).click();

  await page.getByLabel("Deliverable 2 due month", { exact: true }).fill("500"); // the backend refuses it
  const alert = page.getByRole("alert").filter({ hasText: "Deliverables (3.1c), row 2, column due month" });
  await expect(alert).toBeVisible();

  await page.getByLabel("Deliverable 2 due month", { exact: true }).fill("12");
  await expect(alert).toHaveCount(0);
  await expect.poll(async () => (await savedPlan(page, ws.id))?.deliverables?.[1]?.due_month).toBe(12);
});

test("when the browser refuses storage, a failed save says a reload loses the edits", async ({ page, request }) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  await page.addInitScript(() => {
    Storage.prototype.setItem = () => {
      throw new Error("private mode");
    };
  });
  let failing = true;
  await page.route(new RegExp(`/api/workspaces/${ws.id}/agent-data$`), (route) => {
    if (route.request().method() === "PATCH" && failing) {
      return route.fulfill({ status: 502, contentType: "application/json", body: JSON.stringify({ error: "external_api_error", message: "The database did not answer." }) });  // prettier-ignore
    }
    return route.fallback();
  });
  await openManagement(page);
  await page.getByLabel("WP1 Objectives", { exact: true }).fill("Kept only in this tab");

  const alert = page.getByRole("alert").filter({ hasText: "This browser does not keep your unsaved edits" });
  await expect(alert).toBeVisible();
  await expect(alert).toContainText("Unsaved edits are lost if you reload this page");

  // C39 (ticket 25): reloading now asks first; staying keeps the edit on screen
  const leaving = page.waitForEvent("dialog");
  void page.reload({ timeout: 5_000 }).catch(() => {}); // the stay below cancels the reload
  const dialog = await leaving;
  expect(dialog.type()).toBe("beforeunload");
  await dialog.dismiss();
  await expect(page.getByLabel("WP1 Objectives", { exact: true })).toHaveValue("Kept only in this tab");  // prettier-ignore

  failing = false;
  await page.getByRole("alert").filter({ hasText: "not saved" }).getByRole("button", { name: "Retry" }).click();
  await expect(alert).toHaveCount(0);
  await expect.poll(async () => (await savedPlan(page, ws.id))?.descriptions?.WP1?.objectives).toBe("Kept only in this tab");  // prettier-ignore
  // saved: nothing is left to lose, so the reload goes through without asking (an unhandled
  // dialog would be dismissed and the reload would never finish)
  await page.reload({ timeout: 15_000 });
});
