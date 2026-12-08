import { expect, LIVE, test } from "./fixtures";

// v1.5: the 📚 Project list tab and the "What idea do you have?" assessment.
test("project list: add and remove an entry for the selected call", async ({ page }) => {
  await page.goto("/planning");
  await page.getByRole("button", { name: /Project list/ }).first().click();
  await expect(page.getByRole("heading", { name: "📚 Project list" })).toBeVisible({ timeout: 20_000 });
  await page.getByLabel("Type").selectOption("regulation");
  await page.getByLabel("Name", { exact: true }).fill("AI Act");
  await page.getByLabel("How we take it into account").fill("high-risk medical AI");
  await page.getByRole("button", { name: "Add", exact: true }).click();
  await expect(page.getByText("high-risk medical AI")).toBeVisible({ timeout: 20_000 });
  await page.getByRole("button", { name: "Remove AI Act" }).click();
  await expect(page.getByText("high-risk medical AI")).toHaveCount(0, { timeout: 20_000 });
});

test("best idea: the agent assesses the consortium's own idea (live)", LIVE, async ({ page }) => {
  test.setTimeout(300_000);
  await page.goto("/planning");
  await page.getByRole("button", { name: /Scientific Excellence\/Best Idea/ }).first().click();
  await expect(page.getByRole("heading", { name: "⚛️🤖 What idea do you have?" })).toBeVisible();
  await page.getByRole("textbox", { name: "Your idea", exact: true }).fill(
    "An explainable AI model that warns ICU teams of sepsis earlier, trained across hospitals without sharing patient data.",  // prettier-ignore
  );
  await page.getByRole("button", { name: "Assess my idea" }).click();
  await expect(page.getByText("Improved idea")).toBeVisible({ timeout: 280_000 });
  await expect(page.getByRole("heading", { name: "European added value" })).toBeVisible();
  await page.getByRole("button", { name: "Use this idea" }).click();
});
