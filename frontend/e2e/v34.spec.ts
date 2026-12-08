import { expect, LIVE, test } from "./fixtures";

// Ticket 20: EU Funding for Startups, follow-up. After "Find matches", a call and a PM Organisation
// are saved to the shortlist (kept after a reload, per account), and "Open a Workspace from this
// call" opens a new Workspace on the Eligibility page with the startup as partner 1 and the call
// selected. (The "new since your last visit" badge needs an hour between visits: tested in pytest.)

test("shortlist a call, then open a Workspace from it with the startup as partner 1", LIVE, async ({ page }) => {  // prettier-ignore
  test.setTimeout(240_000);
  await page.goto("/startups");
  await expect(page.getByRole("region", { name: "Your shortlist" }).getByText("Nothing saved yet.")).toBeVisible();  // prettier-ignore

  await page.getByLabel(/Startup name/).fill("Quantum Sensors");
  await page.getByLabel("Your expertise").fill("We build low-power quantum magnetometers for medical imaging and have run two hospital pilots.");  // prettier-ignore
  await page.getByLabel("Domain keywords").fill("quantum sensing, medical imaging");
  await page.getByLabel("Country", { exact: true }).selectOption("Estonia");
  await page.getByLabel(/Team size/).fill("8");
  await page.getByLabel(/Technology provider/).check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();
  await page.getByRole("button", { name: "Find matches" }).click();

  const calls = page.getByRole("list", { name: "Matching calls" });
  await expect(calls).toBeVisible({ timeout: 200_000 });
  const first = calls.getByRole("listitem").first();
  const callId = (await first.locator("p").first().innerText()).split(" · ")[0];
  await first.getByRole("button", { name: "☆ Save to shortlist" }).click();
  await expect(first.getByRole("button", { name: "★ On your shortlist" })).toBeVisible();

  const organisations = page.getByRole("list", { name: "PM Organisations" });
  const organisation = organisations.getByRole("listitem").first();
  const organisationName = await organisation.locator("strong").first().innerText();
  await organisation.getByRole("button", { name: "☆ Save to shortlist" }).click();

  await page.reload();
  const shortlist = page.getByRole("list", { name: "Your shortlist" });
  await expect(shortlist.getByText(`Call · ${callId}`)).toBeVisible();
  await expect(shortlist.getByText(organisationName, { exact: true })).toBeVisible();
  await expect(shortlist.getByText(/Suggestions only/)).toBeVisible();

  await shortlist.getByRole("listitem").filter({ hasText: callId }).getByRole("button", { name: "Open a Workspace from this call" }).click();  // prettier-ignore
  await expect(page).toHaveURL(/\/eligibility/);
  const consortium = page.getByRole("region", { name: "Your consortium" });
  await expect(consortium.getByLabel("Name (optional)").first()).toHaveValue("Quantum Sensors", { timeout: 30_000 });  // prettier-ignore
  await expect(consortium.getByLabel("Country", { exact: true }).first()).toHaveValue("Estonia");
  await expect(consortium.getByLabel("Name (optional)")).toHaveCount(3); // the two example partners stay
  await expect(consortium.getByLabel("Check against")).toHaveValue(callId, { timeout: 60_000 }); // the call is listed once its check loads
});
