// Playwright configuration for the end-to-end and accessibility suites.
//
// Runs against an already-running container (BASE_URL, default
// http://localhost:8000). Tests share one database, so they run one at a
// time, and each creates its own data rather than relying on what earlier
// tests did. In CI the container is fresh for every run.
import { defineConfig, devices } from "@playwright/test";

const CI = Boolean(process.env.CI);

export default defineConfig({
  testDir: "tests",
  fullyParallel: false,
  workers: 1,
  retries: CI ? 1 : 0,
  forbidOnly: CI,
  timeout: 60_000,
  expect: { timeout: 10_000 },
  reporter: [
    ["list"],
    ["html", { open: "never", outputFolder: "playwright-report" }],
    ["junit", { outputFile: "junit.xml" }], // for scripts/coverage_summary.py
  ],
  use: {
    baseURL: process.env.BASE_URL ?? "http://localhost:8000",
    locale: "en-GB",
    timezoneId: "Europe/London",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        // Locally, use the installed Google Chrome (no browser download);
        // CI installs Playwright's Chromium and leaves this unset.
        channel: process.env.PW_CHANNEL || undefined,
      },
    },
  ],
});
