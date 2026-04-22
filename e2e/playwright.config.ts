import { defineConfig, devices } from "@playwright/test";

const BACKEND_URL = process.env.RAVEN_BACKEND_URL || "http://localhost:8001";

export default defineConfig({
    testDir: "./tests",
    timeout: 60_000,
    expect: { timeout: 10_000 },
    fullyParallel: false,
    workers: 1,
    reporter: [["list"], ["html", { open: "never" }]],
    use: {
        baseURL: "http://localhost:4173",
        trace: "on-first-retry",
        video: "retain-on-failure",
    },
    webServer: {
        command: `cd ../raven-frontend && npm run build && npx vite preview --port 4173 --host`,
        url: "http://localhost:4173",
        timeout: 120_000,
        reuseExistingServer: !process.env.CI,
        env: {
            VITE_API_BASE_URL: BACKEND_URL,
        },
    },
    projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
    globalSetup: "./helpers/global-setup.ts",
});
