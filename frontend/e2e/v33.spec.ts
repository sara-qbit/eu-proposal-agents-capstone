import { expect, LIVE, test } from "./fixtures";

// Ticket 19: EU Funding for Startups, knowledge. The guide to other EU routes for startups and the
// FAQ are always shown, each with official links; the Team size help explains annual work units.
// After "Find matches", the typical EU contribution an SME partner received in the matching CORDIS
// Projects is shown (from the CORDIS open data, imported with `python -m app.import_cordis`).

test("read the other EU routes and the FAQ, then see what an SME partner typically received", LIVE, async ({ page }) => {  // prettier-ignore
  test.setTimeout(240_000);
  await page.goto("/startups");

  const routes = page.getByRole("list", { name: "Other EU routes for startups" });
  await expect(routes).toBeVisible();
  for (const [name, href] of [
    ["EIC Accelerator", "https://eic.ec.europa.eu/eic-funding-opportunities/eic-accelerator_en"],
    ["EIC Pathfinder", "https://eic.ec.europa.eu/eic-funding-opportunities/eic-pathfinder_en"],
    ["Cascade funding open calls", "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/competitive-calls-cs"],  // prettier-ignore
    ["EIT communities", "https://eit.europa.eu/"],
    ["European Digital Innovation Hubs", "https://european-digital-innovation-hubs.ec.europa.eu/"],
  ]) {
    const route = routes.getByRole("listitem").filter({ hasText: name });
    await expect(route.getByRole("link")).toHaveAttribute("href", href);
  }

  const faq = page.getByRole("region", { name: "Questions startups ask" });
  for (const q of ["Who owns the IP?", "What is the Consortium Agreement?", "When do payments arrive?", "How much reporting is there?", "How is my team size counted for the SME definition?"]) {  // prettier-ignore
    await expect(faq.getByText(q)).toBeVisible();
  }
  await faq.getByText("Who owns the IP?").click();
  await expect(faq.getByText(/The results belong to the partner that creates them/)).toBeVisible();
  await expect(faq.getByRole("link", { name: "European IP Helpdesk" })).toBeVisible();
  await faq.getByText("How is my team size counted for the SME definition?").click();
  await expect(faq.getByText(/annual work units \(AWU\)/)).toBeVisible();
  await expect(page.getByText(/annual work units: part-time and seasonal staff count as fractions/)).toBeVisible(); // Team size help

  await page.getByLabel("Your expertise").fill("We build low-power quantum magnetometers for medical imaging and have run two hospital pilots.");  // prettier-ignore
  await page.getByLabel("Domain keywords").fill("quantum sensing, medical imaging");
  await page.getByLabel("Country", { exact: true }).selectOption("Estonia");
  await page.getByLabel(/Technology provider/).check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();
  await page.getByRole("button", { name: "Find matches" }).click();

  const sme = page.getByRole("region", { name: "Typical EU contribution for an SME partner" });
  await expect(sme).toBeVisible({ timeout: 200_000 });
  await expect(sme.getByText(/An SME partner typically received €[\d,]+ of EU funding/)).toBeVisible();  // prettier-ignore
  await expect(sme.getByText(/From \d+ SME partners? in \d+ of \d+ matching CORDIS Projects/)).toBeVisible();  // prettier-ignore
});
