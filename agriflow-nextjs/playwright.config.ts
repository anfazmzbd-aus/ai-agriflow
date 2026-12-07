import { defineConfig, devices } from "@playwright/test";
import { tmpdir } from "node:os";
import { basename, join, resolve } from "node:path";

const outputDir = process.env.PLAYWRIGHT_OUTPUT_DIR ??
  join(tmpdir(), "agriflow-playwright", basename(resolve("..")));

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 30_000,
  outputDir,
  reporter: [["list"], ["json", { outputFile: join(outputDir, "report.json") }]],
  use: {
    baseURL: "http://127.0.0.1:3144",
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: {
    command: "node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3144",
    cwd: process.cwd(),
    url: "http://127.0.0.1:3144/dashboard",
    reuseExistingServer: false,
    timeout: 60_000,
    gracefulShutdown: { signal: "SIGTERM", timeout: 5_000 },
  },
});
