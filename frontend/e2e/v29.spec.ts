import { expect, test } from "./fixtures";

// Ticket 15: the budget justification. Each main cost item (a partner's cost category) gets a
// justification with the work packages it serves; the amounts come from the budget, the text is
// the user's to edit. A saved justification names the cost items still without a text.
const api = "/api";

test("the budget justification shows each cost item and keeps the user's edits", async ({
  page,
  request,
}) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  const partners = [
    { id: 1, name: "Uni", country: "Germany", status: "MS", type: "HE", gep: true },
    { id: 2, name: "Acme", country: "Spain", status: "MS", type: "SME", gep: false },
  ];
  const budget = { "1": { rate: 5000 }, "2": { rate: 5000 } };
  const r = await request.patch(`${api}/workspaces/${ws.id}`, { data: { target: "c1", partners, budget } });  // prettier-ignore
  expect(r.ok(), await r.text()).toBeTruthy();
  const plan = {
    effort: { WP1: { "1": 10 }, WP2: { "2": 4 } },
    purchases: [{ partner: 2, category: "equipment", cost: 16000, justification: "Sensors" }],
  };
  const justification = [{ partner: 1, category: "a1", wps: ["WP1"], justification: "Coordination staff." }];  // prettier-ignore
  const saved = await request.patch(`${api}/workspaces/${ws.id}/agent-data`, { data: { work_plan: plan, budget_justification: justification } });  // prettier-ignore
  expect(saved.ok(), await saved.text()).toBeTruthy();

  await page.goto("/planning");
  await page.getByRole("button", { name: /Financial Administration\/Budget/ }).click();
  await expect(page.getByRole("heading", { name: "5 – Budget justification" })).toBeVisible({ timeout: 30_000 });  // prettier-ignore
  const uni = page.getByTestId("justification-1-a1");
  await expect(uni).toContainText("€50,000");
  await expect(page.getByLabel("Justification of A. Personnel costs of Uni (Germany)")).toHaveValue("Coordination staff.");  // prettier-ignore
  await expect(page.getByTestId("justification-2-c2")).toContainText("€16,000");
  await expect(page.getByText("C.2 Equipment of Acme (Spain) (€16,000) has no justification yet. Write it in section 5 or ask the agent again.")).toBeVisible();  // prettier-ignore

  await page.getByLabel("Justification of C.2 Equipment of Acme (Spain)").fill("Sensors for the pilot site.");  // prettier-ignore
  await page.getByRole("button", { name: "WP2 for C.2 Equipment of Acme (Spain)" }).click();
  await expect(page.getByText(/C\.2 Equipment of Acme \(Spain\).*has no justification yet/)).toBeHidden({ timeout: 30_000 });  // prettier-ignore
  await page.screenshot({ path: "e2e-report/budget-justification.png", fullPage: true });

  await page.reload();
  await page.getByRole("button", { name: /Financial Administration\/Budget/ }).click();
  await expect(page.getByLabel("Justification of C.2 Equipment of Acme (Spain)")).toHaveValue("Sensors for the pilot site.", { timeout: 30_000 });  // prettier-ignore
  await expect(page.getByRole("button", { name: "WP2 for C.2 Equipment of Acme (Spain)" })).toHaveAttribute("aria-pressed", "true");  // prettier-ignore
});
