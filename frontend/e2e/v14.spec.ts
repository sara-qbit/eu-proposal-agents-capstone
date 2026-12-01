import { expect, test } from "@playwright/test";

// v1.4 stale-call fix: switching the call never shows the previous call's agent results,
// and switching back brings them back.
test("each call keeps its own planning results", async ({ page, request }) => {
  const api = "http://localhost:8000/api";
  const ws = await (await request.post(`${api}/workspaces`)).json();
  await request.patch(`${api}/workspaces/${ws.id}/agent-data`, {
    data: { ideas: [{ title: "Idea only for RIA rules", summary: "s", builds_on: "", beyond: "", excellence: "", publications: [], citations: [] }] },  // prettier-ignore
  });

  await page.goto(`/planning?ws=${ws.id}`);
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await expect(page.getByText("Idea only for RIA rules")).toBeVisible();

  await page.getByLabel("Your call").selectOption("gen-IA");
  await expect(page.getByText(/other call is saved/)).toBeVisible();
  await expect(page.getByText("Idea only for RIA rules")).toHaveCount(0);

  await page.getByLabel("Your call").selectOption("gen-RIA");
  await expect(page.getByText("Idea only for RIA rules")).toBeVisible();
});
