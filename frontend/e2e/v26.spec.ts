import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// Ticket 12: Management and Implementation in Part B section 3, part 2. Critical risks (3.1e),
// staff effort (3.1f), subcontracting (3.1g), purchase costs (3.1h) and consortium capacity
// (3.2) are edited, autosaved and come back after a reload; a refused edit in a new table names
// its table, row and column (C8).
const api = "/api";

async function openManagement(page: Page) {
  await page.goto("/planning");
  await page
    .getByRole("button", { name: /Management and Implementation/ })
    .first()
    .click();
}

async function savedPlan(page: Page, id: string) {
  return (
    await (await page.request.get(`${api}/workspaces/${id}/agent-data`)).json()
  ).work_plan;
}

test("each new section 3 table is edited, autosaved and shown again after a reload", async ({
  page,
  request,
}) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as {
    id: string;
  };
  await openManagement(page);

  // 3.1e
  await page.getByRole("button", { name: "+ Add risk" }).click();
  await page
    .getByLabel("Risk 1 description", { exact: true })
    .fill("Pilot site delays");
  await page
    .getByLabel("Risk 1 likelihood", { exact: true })
    .selectOption("high");
  await page.getByLabel("Risk 1 severity", { exact: true }).selectOption("low");
  await page.getByLabel("Risk 1 in WP2", { exact: true }).check();
  await page
    .getByLabel("Risk 1 mitigation", { exact: true })
    .fill("Back-up sites");
  // 3.1f
  const effort = page.getByLabel(/person-months in WP1$/).first();
  await effort.fill("7");
  await expect(page.getByTestId("effort-total-WP1")).toHaveText("7");
  // 3.1g
  await page.getByRole("button", { name: "+ Add subcontract" }).click();
  await page
    .getByLabel("Subcontract 1 task", { exact: true })
    .fill("Financial audit");
  await page.getByLabel("Subcontract 1 cost", { exact: true }).fill("5000");
  await page
    .getByLabel("Subcontract 1 justification", { exact: true })
    .fill("Required certificate");
  // 3.1h
  await page.getByRole("button", { name: "+ Add purchase cost" }).click();
  await page
    .getByLabel("Purchase 1 category", { exact: true })
    .selectOption("equipment");
  await page.getByLabel("Purchase 1 cost", { exact: true }).fill("12000");
  await page
    .getByLabel("Purchase 1 justification", { exact: true })
    .fill("Test servers");
  // 3.2
  await page
    .getByLabel("Consortium capacity", { exact: true })
    .fill("Partner 1 brings the data.");

  await expect
    .poll(async () => {
      const plan = await savedPlan(page, ws.id);
      return [plan?.risks?.[0]?.mitigation, plan?.subcontracting?.[0]?.justification, plan?.purchases?.[0]?.justification, plan?.capacity]; // prettier-ignore
    })
    .toEqual([
      "Back-up sites",
      "Required certificate",
      "Test servers",
      "Partner 1 brings the data.",
    ]);
  const plan = await savedPlan(page, ws.id);
  expect(plan.risks[0]).toMatchObject({ description: "Pilot site delays", likelihood: "high", severity: "low", wps: ["WP2"] }); // prettier-ignore
  expect(plan.effort.WP1["1"]).toBe(7);
  expect(plan.subcontracting[0]).toMatchObject({
    task: "Financial audit",
    cost: 5000,
  });
  expect(plan.purchases[0]).toMatchObject({
    category: "equipment",
    cost: 12000,
  });

  await page.reload();
  await page
    .getByRole("button", { name: /Management and Implementation/ })
    .first()
    .click();
  await expect(
    page.getByLabel("Risk 1 description", { exact: true }),
  ).toHaveValue("Pilot site delays");
  await expect(
    page.getByLabel("Risk 1 likelihood", { exact: true }),
  ).toHaveValue("high");
  await expect(page.getByLabel("Risk 1 in WP2", { exact: true })).toBeChecked();
  await expect(page.getByLabel(/person-months in WP1$/).first()).toHaveValue(
    "7",
  );
  await expect(
    page.getByLabel("Subcontract 1 cost", { exact: true }),
  ).toHaveValue("5000");
  await expect(
    page.getByLabel("Purchase 1 category", { exact: true }),
  ).toHaveValue("equipment");
  await expect(page.getByLabel("Purchase 1 cost", { exact: true })).toHaveValue(
    "12000",
  );
  await expect(
    page.getByLabel("Consortium capacity", { exact: true }),
  ).toHaveValue("Partner 1 brings the data.");

  // the Planner flags a risk without mitigation
  await page.getByRole("button", { name: "+ Add risk" }).click();
  await expect(page.getByText("Risk 2 has no mitigation yet. Say how you reduce it in table 3.1e.")).toBeVisible({ timeout: 60_000 }); // prettier-ignore
});

test("a refused edit in a new table names its table, row and column", async ({
  page,
  request,
}) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as {
    id: string;
  };
  let refuse = true;
  await page.route(
    new RegExp(`/api/workspaces/${ws.id}/agent-data$`),
    async (route) => {
      const req = route.request();
      const body = req.method() === "PATCH" ? req.postDataJSON() : null;
      // under load the first click can be saved on its own: wait for the save with row 2
      if (body && refuse && body.work_plan?.purchases?.length >= 2) {
        // a cost typed as text, as an older page could send it: the backend refuses it
        body.work_plan.purchases[1].cost = "lots";
        return route.continue({ postData: JSON.stringify(body) });
      }
      return route.fallback();
    },
  );
  await openManagement(page);
  await page.getByRole("button", { name: "+ Add purchase cost" }).click();
  await page.getByRole("button", { name: "+ Add purchase cost" }).click();

  const alert = page
    .getByRole("alert")
    .filter({ hasText: "Purchase costs (3.1h), row 2, column cost" });
  await expect(alert).toBeVisible();

  refuse = false;
  await page.getByLabel("Purchase 2 cost", { exact: true }).fill("300");
  await expect(alert).toHaveCount(0);
  await expect
    .poll(async () => (await savedPlan(page, ws.id))?.purchases?.[1]?.cost)
    .toBe(300);
});
