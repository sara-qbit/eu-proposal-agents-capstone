import { expect, test as base } from "@playwright/test";

// Ticket 07: every app page needs a signed-in user. Each journey registers its own fresh user
// (through the Next /api proxy, so the session cookie lands in the page's browser context) and
// its `request` shares that cookie.
export const PASSWORD = "correct horse battery";

export const freshEmail = () => `e2e-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@example.com`;  // prettier-ignore

export const test = base.extend<{ signedIn: void }>({
  request: async ({ page }, provide) => {
    await provide(page.request);
  },
  signedIn: [
    async ({ page }, provide) => {
      const resp = await page.request.post("/api/auth/register", {
        data: { email: freshEmail(), password: PASSWORD, invite_code: process.env.E2E_INVITE_CODE || "" },  // prettier-ignore
      });
      expect(resp.ok(), await resp.text()).toBeTruthy();
      await provide();
    },
    { auto: true },
  ],
});

/** Journeys that call the live model or outside services: the `live` project runs them after the
 * others, one at a time, with one retry (C22). Every other journey uses recorded answers. */
export const LIVE = { tag: "@live" };

/** For journeys that start signed out (the sign-in screens themselves). */
export const signedOutTest = base;

export { expect };
