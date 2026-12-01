import { expect, test } from "@playwright/test";

test("share link button and the impact chat are available", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/planning");
  await page.getByRole("button", { name: /Share workspace/ }).click();
  await expect(page.getByText("Anyone with the link can edit this workspace.")).toBeVisible();
  const link = await page.evaluate(() => navigator.clipboard.readText());
  expect(link).toMatch(/\?ws=[0-9a-f]{12}$/);
  await page.getByRole("button", { name: /Impact/ }).first().click();
  await expect(page.getByText(/Ask the ⚛️🤖 Scientific Excellence Agent about impact/)).toBeVisible();
});
