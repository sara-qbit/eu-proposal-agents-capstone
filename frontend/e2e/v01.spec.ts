import { expect, LIVE, test } from "./fixtures";

test("overview shows the hero and the model selector", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Your proposal Planning and Preparation become easy with AI Agents.")).toBeVisible();
  await page.getByRole("button", { name: /Model:/ }).click();
  await expect(page.getByRole("option", { name: /Gemini/ })).toBeVisible();
});

test("search finds live calls and opens eligibility", LIVE, async ({ page }) => {
  await page.goto("/search");
  await page.getByPlaceholder(/Describe your project idea/).fill("AI for flexible electricity grids");
  await page.getByRole("button", { name: /Search with Search Agent/ }).click();
  await expect(page.getByText(/Search Agent is scanning/)).toBeHidden({ timeout: 90_000 });
  await expect(page.getByRole("heading", { name: /calls? match/ })).toBeVisible();
  await expect(page.getByText("match", { exact: true }).first()).toBeVisible();
  const firstCheck = page.getByRole("button", { name: "Proceed", exact: true }).first();
  await expect(firstCheck).toBeVisible({ timeout: 90_000 });
  await page.screenshot({ path: "e2e-report/search.png", fullPage: true });
  await firstCheck.click();
  await expect(page).toHaveURL(/eligibility\?call=/);
  await expect(page.getByText("Checking against")).toBeVisible();
  await expect(page.getByText(/Looks eligible|Not eligible yet|Closed call/)).toBeVisible({ timeout: 90_000 });
  await page.screenshot({ path: "e2e-report/eligibility.png", fullPage: true });
});

test("eligibility reacts to the consortium", async ({ page }) => {
  await page.goto("/eligibility");
  await page.getByRole("combobox").first().selectOption("gen-RIA");
  await expect(page.getByText("Looks eligible")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: "Remove partner 3" }).click();
  await expect(page.getByText("Not eligible yet")).toBeVisible({ timeout: 30_000 });
});
