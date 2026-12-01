import { expect, test } from "@playwright/test";

// v1.6: the TRL comes from the call; a call without a TRL says so instead of using a default.
test("planning shows where the TRL comes from", async ({ page }) => {
  await page.goto("/planning");
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  const note = page.getByTestId("trl-note");
  await expect(note).toBeVisible({ timeout: 30_000 });
  await expect(note).toHaveText(/does not state a TRL|From the call:/);
});
