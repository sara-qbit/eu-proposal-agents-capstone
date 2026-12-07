import { expect, test } from "./fixtures";

// Ticket 14: 🧾 Financial Administration/Budget. A monthly personnel rate turns the staff
// effort of table 3.1f into personnel costs; the totals and the check against the call's budget
// per project follow at once. Funding Rules keeps the rates and links to the budget.
const api = "/api";

test("a monthly rate updates personnel costs, the totals and the call check", async ({
  page,
  request,
}) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  const partners = [
    { id: 1, name: "Uni", country: "Germany", status: "MS", type: "HE", gep: true },
    { id: 2, name: "Acme", country: "Spain", status: "MS", type: "SME", gep: false },
  ];
  // example call c1: RIA, €6–8M per project
  const r = await request.patch(`${api}/workspaces/${ws.id}`, { data: { target: "c1", partners } });  // prettier-ignore
  expect(r.ok(), await r.text()).toBeTruthy();
  const plan = { effort: { WP1: { "1": 10, "2": 4 } } };
  await request.patch(`${api}/workspaces/${ws.id}/agent-data`, { data: { work_plan: plan } });

  await page.goto("/planning");
  await page.getByRole("button", { name: /Funding Rules/ }).click();
  await page.getByRole("button", { name: "Open the budget" }).click();
  await expect(page.getByRole("heading", { name: "3 – Budget for the proposal" })).toBeVisible({ timeout: 30_000 });  // prettier-ignore
  await expect(page.getByText("Register a PIC for Uni (Germany), Acme (Spain) before you submit.")).toBeVisible();  // prettier-ignore

  await page.getByLabel("Monthly personnel rate of Uni (Germany)").fill("5000");
  // 10 person-months x €5,000 = €50,000 personnel, + 25% indirect = €62,500
  await expect(page.getByText("10 person-months → personnel €50,000")).toBeVisible({ timeout: 30_000 });  // prettier-ignore
  await expect(page.getByTestId("budget-total-costs")).toHaveText("€62,500");
  await expect(page.getByTestId("budget-total-eu")).toHaveText("€62,500");
  await expect(page.getByText("Your EU contribution fits this call’s €6–8M per project.")).toBeVisible();  // prettier-ignore
  await expect(page.getByText(/Acme \(Spain\) has 4 person-months in table 3\.1f but no monthly personnel rate yet/)).toBeVisible();  // prettier-ignore

  await page.screenshot({ path: "e2e-report/budget.png", fullPage: true });
  await page.getByLabel("Monthly personnel rate of Uni (Germany)").fill("700000");
  await expect(page.getByText(/Your EU contribution \(€8,750,000\) is above this call’s €6–8M per project/)).toBeVisible({ timeout: 30_000 });  // prettier-ignore

  await page.reload();
  await page.getByRole("button", { name: /Financial Administration\/Budget/ }).click();
  await expect(page.getByLabel("Monthly personnel rate of Uni (Germany)")).toHaveValue("700000", { timeout: 30_000 });  // prettier-ignore
});
