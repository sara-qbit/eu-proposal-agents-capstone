import { expect, LIVE, test } from "./fixtures";

// Ticket 17: EU Funding for Startups, "Find matches". From a saved Startup Profile the page ranks
// open and forthcoming calls (each with its deadline countdown and budget per project) and lists
// PM Organisations from CORDIS Projects, each with the "suggestions only" disclaimer. The latest
// matches are saved with the profile, so they come back after a reload.

test("find matches from a saved profile, see calls and PM Organisations, reload and see them again", LIVE, async ({ page }) => {  // prettier-ignore
  test.setTimeout(240_000);
  await page.goto("/startups");
  const find = page.getByRole("button", { name: "Find matches" });
  await expect(find).toBeDisabled(); // nothing to match before a profile is saved

  await page.getByLabel("Your expertise").fill("We build AI forecasting for smart grid flexibility and energy storage in distribution grids.");  // prettier-ignore
  await page.getByLabel("Domain keywords").fill("smart grid, energy flexibility");
  await page.getByLabel("Country", { exact: true }).selectOption("Estonia");
  await page.getByLabel(/Technology provider/).check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();

  await find.click();
  const calls = page.getByRole("list", { name: "Matching calls" });
  await expect(calls).toBeVisible({ timeout: 200_000 });
  const first = calls.getByRole("listitem").first();
  await expect(first.getByText(/Deadline .* (days? left|closes today)/)).toBeVisible();
  await expect(first.getByText(/EU contribution per project|Budget per project: see the call/)).toBeVisible();  // prettier-ignore
  await expect(calls.getByText("· Closed")).toHaveCount(0); // closed calls are never matched

  const organisations = page.getByRole("region", { name: "PM Organisations" });
  await expect(organisations).toBeVisible();
  const orgItems = organisations.getByRole("listitem").filter({ hasText: "Suggestions only" });
  await expect(orgItems.first().getByText(/Coordinated \d+ matching CORDIS Projects?/)).toBeVisible();  // prettier-ignore

  const firstTitle = await first.getByRole("link").first().innerText();
  await page.reload();
  await expect(page.getByRole("button", { name: "Find matches again" })).toBeVisible();
  await expect(page.getByRole("list", { name: "Matching calls" }).getByRole("link", { name: firstTitle }).first()).toBeVisible();  // prettier-ignore
});
