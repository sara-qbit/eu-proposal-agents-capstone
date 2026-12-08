import { defineConfig } from "vitest/config";

// Unit tests for the shared frontend hooks (ticket 25, C14). Playwright journeys live in e2e/.
export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["src/**/*.test.{ts,tsx}"],
  },
});
