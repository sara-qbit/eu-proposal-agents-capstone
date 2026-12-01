import { defineConfig } from "@playwright/test";

// End-to-end click test (optional task Medium 4). Needs the backend on :8000 and
// `npm run dev` on :3000 (or set E2E_BASE_URL).
export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:3000",
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
  },
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e-report" }]],
});
