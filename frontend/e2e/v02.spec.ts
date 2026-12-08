import { expect, LIVE, test } from "./fixtures";

test("planning: planner, preparation and funding rules work without AI", async ({
  page,
}) => {
  await page.goto("/planning");
  await expect(
    page.getByRole("heading", { name: /Planning/ }).first(),
  ).toBeVisible();
  await page
    .getByRole("button", { name: /Management and Implementation/ })
    .click();
  await expect(
    page.getByText("Link each work package to your objectives."),
  ).toBeVisible({ timeout: 30_000 });
  await page
    .getByRole("button", { name: /Preparation/ })
    .first()
    .click();
  await expect(page.getByText(/of 10 done/)).toBeVisible();
  await page.getByRole("button", { name: /Funding Rules/ }).click();
  await expect(page.getByText(/Funding rate/i).first()).toBeVisible();
  // ticket 14: the budget planner moved to 🧾 Financial Administration/Budget
  await page.getByRole("button", { name: "Open the budget" }).click();
  await expect(page.getByText(/Total project costs/i)).toBeVisible({ timeout: 30_000 });
  await page.screenshot({
    path: "e2e-report/planning-funding.png",
    fullPage: true,
  });
});

test("best idea: the Scientific Excellence Agent generates ideas (live)", LIVE, async ({
  page,
}) => {
  test.setTimeout(300_000);
  await page.goto("/planning");
  await page
    .getByRole("button", { name: /Scientific Excellence\/Best Idea/ })
    .click();
  await page.getByRole("button", { name: /Generate ideas/ }).click();
  await expect(page.getByText("Idea 1", { exact: true })).toBeVisible({
    timeout: 280_000,
  });
  await page.screenshot({ path: "e2e-report/ideas.png", fullPage: true });
});

test("impact and work plan: the agents fill both tabs (live)", LIVE, async ({
  page,
}) => {
  test.setTimeout(480_000);
  await page.goto("/planning");
  await page
    .getByRole("button", { name: /Impact/ })
    .first()
    .click();
  await page.getByRole("button", { name: /Generate impact plan/ }).click();
  await expect(
    page.getByLabel(/Expected Outcomes → our results row 1: Our result/),
  ).toBeVisible({ timeout: 240_000 });
  await page.screenshot({ path: "e2e-report/impact.png", fullPage: true });
  await page
    .getByRole("button", { name: /Management and Implementation/ })
    .click();
  await page.getByRole("button", { name: /Draft work plan/ }).click();
  await expect(
    page.getByRole("button", { name: /Draft the work plan again/ }),
  ).toBeVisible({ timeout: 220_000 });
  await expect(
    page.getByLabel("Deliverable 1 name", { exact: true }),
  ).not.toHaveValue("");
  await page.screenshot({ path: "e2e-report/work-plan.png", fullPage: true });
});
