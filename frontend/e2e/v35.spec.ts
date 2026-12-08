import { expect, test } from "./fixtures";

// Ticket 21: typed views. The views lost @ts-nocheck; these steps check the carried-over fixes
// that came with them. C46: table 3.1f names an affiliated entity with its role, as the budget
// shows it (where it has no beneficiary number).
const api = "/api";

test("table 3.1f names an affiliated entity with its role, like the budget", async ({ page, request }) => {  // prettier-ignore
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  const partners = [
    { id: 1, name: "Uni", country: "Germany", status: "MS", type: "HE", gep: true },
    { id: 2, name: "Uni Lab", country: "Germany", status: "MS", type: "RES", gep: true, role: "affiliated", affiliated_to: 1 },  // prettier-ignore
    { id: 3, name: "Acme", country: "Spain", status: "MS", type: "SME", gep: false },
  ];
  const r = await request.patch(`${api}/workspaces/${ws.id}`, { data: { target: "c1", partners } });
  expect(r.ok(), await r.text()).toBeTruthy();

  await page.goto("/planning");
  await page.getByRole("button", { name: /Management and Implementation/ }).first().click();
  await expect(page.getByTestId("effort-partner-2")).toHaveText("Uni Lab (Germany) · Affiliated entity", { timeout: 30_000 });  // prettier-ignore
  await expect(page.getByTestId("effort-partner-3")).toHaveText("Acme (Spain)");

  await page.getByRole("button", { name: /Financial Administration\/Budget/ }).click();
  const lab = page.getByTestId("budget-row-2");
  await expect(lab).toContainText("Uni Lab · Affiliated entity", { timeout: 30_000 }); // the country has its own column
  await expect(page.getByTestId("budget-row-3")).toContainText("Acme");
});
