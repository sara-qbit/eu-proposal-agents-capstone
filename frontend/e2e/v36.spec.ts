import { expect, test } from "./fixtures";

// Ticket 25 (C37): the Four Page Proposal carries the "AI-generated draft" label, like the
// Pager-Proposal (live journey v03). The agents' answer is recorded here: the run pauses for the
// partners' decision, and the saved draft is the one the page then loads.
const DRAFT = {
  kind: "four",
  title: "Recorded GRIDFLEX: AI for flexible electricity grids",
  parts: [
    { key: "excellence", heading: "1. Excellence", by: "sea", paras: ["Recorded objectives and ambition."] },  // prettier-ignore
    { key: "implementation", heading: "3. Quality and efficiency of the implementation", by: "pm", paras: ["Recorded work plan."] },  // prettier-ignore
  ],
  evaluations: [],
  status: "in_review",
  thread_id: "recorded-thread",
  for_target: "",
};

test("a Four Page draft is labelled as AI-generated", async ({ page }) => {
  let generated = false;
  await page.route("**/api/workspaces/*/actions/four", (route) => {
    generated = true;
    const pause = { type: "interrupt", thread_id: "recorded-thread", value: { type: "review" } };
    return route.fulfill({
      status: 200,
      contentType: "text/event-stream",
      body: `event: interrupt\ndata: ${JSON.stringify(pause)}\n\n`,
    });
  });
  await page.route("**/api/workspaces/*/agent-data", async (route) => {
    if (!generated || route.request().method() !== "GET") return route.continue();
    const saved = await (await route.fetch()).json();
    return route.fulfill({ json: { ...saved, four: DRAFT } });
  });

  await page.goto("/four-page");
  await page.getByRole("button", { name: /Generate Four Page Proposal/ }).click();

  await expect(page.getByRole("heading", { name: DRAFT.title })).toBeVisible();
  await expect(page.getByRole("note").filter({ hasText: "AI-generated draft, check before submitting" })).toBeVisible();  // prettier-ignore
});
