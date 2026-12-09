import { defineConfig } from "@playwright/test";

// End-to-end click test (optional task Medium 4). Needs the backend on :8000 and
// `npm run dev` on :3000 (or set E2E_BASE_URL, e.g. the Docker Compose stack on :3000).
// Ticket 26: start the backend with REQUESTS_PER_ADDRESS=1000. Every journey registers or signs in
// from this one address, past the limit of 10 per 15 minutes that protects the public demo.
//
// C22 (ticket 25): journeys tagged @live call the live model or outside services. They run in
// their own project after the others, one at a time, retried once: a busy backend or a model's
// off answer must not fail a journey that tests the app's own code. Run one project alone with
// `npx playwright test --project=deterministic` or `--project=live --no-deps`.
export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:3000",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "deterministic", grepInvert: /@live/ },
    { name: "live", grep: /@live/, workers: 1, retries: 1, dependencies: ["deterministic"] },
  ],
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e-report" }]],
});
