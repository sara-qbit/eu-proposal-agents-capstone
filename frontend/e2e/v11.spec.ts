import { expect, test } from "./fixtures";

// The share link button left in ticket 07 (the ?ws= link grants nothing now); ticket 09
// brings sharing back with roles and expiry.
test("the impact chat is available", async ({ page }) => {
  await page.goto("/planning");
  await page.getByRole("button", { name: /Impact/ }).first().click();
  await expect(page.getByText(/Ask the ⚛️🤖 Scientific Excellence Agent about impact/)).toBeVisible();
});
