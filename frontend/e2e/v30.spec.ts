import { expect, signedOutTest, test } from "./fixtures";

// Ticket 16: EU Funding for Startups. The page opens with the overview; the Startup Profile is
// saved to the account; eligibility at a glance follows from pure rules (SME definition, funding
// rate, country status, register a PIC first). Signed out, the overview is readable.

test("open the page, fill the profile, see eligibility at a glance, reload and see the profile", async ({ page }) => {  // prettier-ignore
  await page.goto("/");
  await page.getByRole("link", { name: "EU Funding for Startups" }).first().click();
  await expect(page).toHaveURL(/\/startups$/);
  await expect(page.getByRole("heading", { name: /Are you a startup with deep expertise and skills in a specialised domain/ })).toBeVisible();  // prettier-ignore
  await expect(page.getByRole("heading", { name: "Why consortia need startups" })).toBeVisible();
  await expect(page.getByText("Save your Startup Profile to see your SME status")).toBeVisible();

  await page.getByLabel("Startup name").fill("Quantum Sensors");
  await page.getByLabel("Your expertise").fill("Low-power quantum magnetometers for medical imaging.");  // prettier-ignore
  await page.getByLabel("Domain keywords").fill("quantum sensing, medical imaging");
  await page.getByLabel("Country", { exact: true }).selectOption("Estonia");
  await page.getByLabel("Team size").fill("8");
  await page.getByLabel("Founding year").fill("2021");
  await page.getByLabel("Technology readiness (TRL)").selectOption("5");
  await page.getByLabel("Annual turnover (€)").fill("1,5");
  await page.getByLabel(/Technology provider/).check();
  await page.getByLabel(/Pilot or demonstration site/).check();
  await page.getByLabel("Past grants").fill("EIC Pathfinder 2023");
  await page.getByLabel("Available time for a project").selectOption("quarter");
  // an amount that could be read two ways is refused, never saved as another amount
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("The turnover is an amount in euro as a whole number, such as 900000.")).toBeVisible();  // prettier-ignore
  await page.getByLabel("Annual turnover (€)").fill("900.000");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();
  await expect(page.getByLabel("Annual turnover (€)")).toHaveValue("900000");

  const glance = page.getByRole("region", { name: "Eligibility at a glance" });
  await expect(glance.getByText("SME: micro enterprise")).toBeVisible();
  await expect(glance.getByText("EU Member State · Widening country")).toBeVisible();
  await expect(glance.getByText("consortia actively look for partners like you")).toBeVisible();
  await expect(glance.getByText("70% of your eligible costs")).toBeVisible();
  await expect(glance.getByText(/get its 9-digit PIC/)).toBeVisible();

  // a wrong value is refused with its own message
  await page.getByLabel("Founding year").fill("2999");
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("The founding year is a year from the past, such as 2021.")).toBeVisible();  // prettier-ignore

  // the saved profile comes back after a reload (not the refused year)
  await page.reload();
  await expect(page.getByLabel("Startup name")).toHaveValue("Quantum Sensors");
  await expect(page.getByLabel("Domain keywords")).toHaveValue("quantum sensing, medical imaging");
  await expect(page.getByLabel("Country", { exact: true })).toHaveValue("Estonia");
  await expect(page.getByLabel("Founding year")).toHaveValue("2021");
  await expect(page.getByLabel(/Pilot or demonstration site/)).toBeChecked();
  await expect(page.getByLabel(/Data provider/)).not.toBeChecked();
  await expect(glance.getByText("SME: micro enterprise")).toBeVisible();
});

signedOutTest("signed out, the startups overview is readable and the profile asks to sign in", async ({ page }) => {  // prettier-ignore
  await page.goto("/");
  await page.getByRole("link", { name: "EU Funding for Startups" }).click();
  await expect(page.getByRole("heading", { name: "What you gain" })).toBeVisible();
  await expect(page.getByText("Sign in or create an account (on the right) to fill in your Startup Profile.")).toBeVisible();  // prettier-ignore
  await expect(page.getByLabel("Email")).toBeVisible();
});
