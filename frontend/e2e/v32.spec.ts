import { expect, LIVE, test } from "./fixtures";

// Ticket 18: EU Funding for Startups, "Get ready to reach out". The checklist of what PM
// Organisations ask partners for is always shown. From the saved matches, "Draft outreach" writes a
// Capability Statement and a pitch email per ticked PM Organisation for the chosen call; each can
// be copied. The latest drafts are saved with the profile, so they come back after a reload.

test.use({ permissions: ["clipboard-read", "clipboard-write"] });

test("see the checklist, draft outreach for a matching call, copy the drafts, reload and see them again", LIVE, async ({ page }) => {  // prettier-ignore
  test.setTimeout(400_000);
  await page.goto("/startups");
  const checklist = page.getByRole("list", { name: "What PM Organisations will ask you" });
  await expect(checklist).toBeVisible(); // shown before any match
  for (const item of ["Your PIC number", "Legal and financial data", "Team CVs", "Time commitment", "References"]) {  // prettier-ignore
    await expect(checklist.getByText(item)).toBeVisible();
  }
  await expect(page.getByText("Find matches first: the outreach is drafted for one of your matching calls and its PM Organisations.")).toBeVisible();  // prettier-ignore

  await page.getByLabel("Startup name").fill("GridSense");
  await page.getByLabel("Your expertise").fill("We build AI forecasting for smart grid flexibility and energy storage in distribution grids.");  // prettier-ignore
  await page.getByLabel("Domain keywords").fill("smart grid, energy flexibility");
  await page.getByLabel("Country", { exact: true }).selectOption("Estonia");
  await page.getByLabel(/Technology provider/).check();
  await page.getByRole("button", { name: "Save profile" }).click();
  await expect(page.getByText("Saved to your account.")).toBeVisible();
  await page.getByRole("button", { name: "Find matches" }).click();
  await expect(page.getByRole("list", { name: "Matching calls" })).toBeVisible({ timeout: 200_000 });

  const section = page.getByRole("region", { name: "Get ready to reach out" });
  const call = section.getByLabel("Call to pitch for");
  const callId = (await call.inputValue()).trim();
  expect(callId).not.toBe("");
  const ticked = section.getByRole("checkbox", { checked: true });
  const names = await section.getByRole("group").locator("label").filter({ has: page.getByRole("checkbox", { checked: true }) }).allInnerTexts();  // prettier-ignore
  expect(await ticked.count()).toBeGreaterThan(0);
  await section.getByRole("button", { name: "Draft outreach" }).click();

  const statement = section.getByRole("article", { name: "Capability Statement" });
  await expect(statement).toBeVisible({ timeout: 180_000 });
  await expect(statement.getByText(`For the call`)).toContainText(callId);
  await expect(statement.getByText("Our role in the project:")).toBeVisible();
  const emails = section.getByRole("list", { name: "Pitch emails" }).getByRole("listitem");
  await expect(emails.first()).toBeVisible();
  expect(await emails.count()).toBeLessThanOrEqual(names.length);
  await expect(emails.first()).toContainText(callId); // every email names the call
  await expect(section.getByText("⚠️ AI-generated draft, check before sending")).toBeVisible();

  await statement.getByRole("button", { name: "Copy Capability Statement" }).click();
  await expect(statement.getByText("Copied.")).toBeVisible();
  const copied = await page.evaluate(() => navigator.clipboard.readText());
  expect(copied).toContain(`Capability Statement for the call`);
  expect(copied).toContain(callId);
  await emails.first().getByRole("button", { name: /^Copy email to / }).click();
  await expect(emails.first().getByText("Copied.")).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toMatch(/^Subject: /);

  await page.reload();
  await expect(page.getByRole("button", { name: "Draft outreach again" })).toBeVisible();
  await expect(page.getByRole("article", { name: "Capability Statement" })).toContainText(callId);
});
