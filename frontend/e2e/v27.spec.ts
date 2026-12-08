import { expect, test } from "./fixtures";

// Ticket 13 (C21): a new work plan shows the work packages and tables the agent wrote, and
// keeps every other unsaved edit on screen (it no longer reloads the whole Workspace): a Workspace
// field and another agent result's table (C45).
// The Action's answer is recorded here, so no live model is needed.
const api = "/api";
const PUBS_PLACEHOLDER = "e.g. Deep learning for short-term load forecasting, 2024";
const OUTCOME_CELL = "1. Expected Outcomes → our results row 1: Expected Outcome";

function recordedResult() {
  const wp = (id: number, name: string) => ({ id, name, start: 1, end: 36, lead: null });
  const event = {
    type: "result",
    action: "work_plan",
    agent_data: {
      work_plan: {
        descriptions: {},
        deliverables: [{ number: "D1.1", name: "Recorded handbook", wp: "WP1", lead: null, type: "R", dissemination: "PU", due_month: 3 }],  // prettier-ignore
        milestones: [],
        risks: [],
        effort: {},
        subcontracting: [],
        purchases: [],
        capacity: "",
        governance: "",
      },
    },
    wps: [wp(1, "Recorded management"), wp(2, "Recorded pilots")],
    usage: { input_tokens: 0, output_tokens: 0, cost_usd: 0, model: "" },
  };
  return `event: result\ndata: ${JSON.stringify(event)}\n\n`;
}

test("a new work plan keeps unsaved edits elsewhere on screen", async ({ page, request }) => {
  const ws = (await (await request.post(`${api}/workspaces`)).json()) as { id: string };
  // the backend is down for the publications edit only: it stays unsaved
  await page.route(`**/api/workspaces/${ws.id}`, (route) =>
    route.request().method() === "PATCH" && (route.request().postData() || "").includes('"pubs"')
      ? route.abort()
      : route.continue(),
  );
  // C45 (ticket 25): and down for the Impact table edit (another agent result) too
  await page.route(`**/api/workspaces/${ws.id}/agent-data`, (route) =>
    route.request().method() === "PATCH" && (route.request().postData() || "").includes('"impact_plan"')
      ? route.abort()
      : route.continue(),
  );
  await page.route(`**/api/workspaces/${ws.id}/actions/work_plan`, (route) =>
    route.fulfill({ status: 200, contentType: "text/event-stream", body: recordedResult() }),
  );
  await page.goto("/planning");
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).click();
  await page.getByPlaceholder(PUBS_PLACEHOLDER).fill("Our unsaved paper, 2025");
  await page.getByRole("button", { name: /Impact/ }).first().click();
  await page.getByRole("button", { name: "+ Add row" }).first().click();
  await page.getByLabel(OUTCOME_CELL, { exact: true }).fill("Our unsaved outcome");

  await page.getByRole("button", { name: /Management and Implementation/ }).first().click();
  await page.getByRole("button", { name: /Draft work plan/ }).click();

  const names = () => page.locator('input[type="text"]').evaluateAll((els) => els.map((e) => (e as HTMLInputElement).value));  // prettier-ignore
  await expect.poll(names).toEqual(expect.arrayContaining(["Recorded management", "Recorded pilots"]));  // prettier-ignore
  await expect(page.getByLabel("Deliverable 1 name", { exact: true })).toHaveValue("Recorded handbook");  // prettier-ignore

  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).click();
  await expect(page.getByPlaceholder(PUBS_PLACEHOLDER)).toHaveValue("Our unsaved paper, 2025");
  await page.getByRole("button", { name: /Impact/ }).first().click();
  await expect(page.getByLabel(OUTCOME_CELL, { exact: true })).toHaveValue("Our unsaved outcome");
});
