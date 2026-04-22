import { ensureModelPulled } from "./ollama.js";
import { resetDatabase } from "./reset.js";
import { seedAll } from "./seed.js";

export default async function globalSetup() {
    await waitForHealth(process.env.RAVEN_BACKEND_URL || "http://localhost:8001");
    await ensureModelPulled();
    await resetDatabase();
    const seeded = await seedAll();

    process.env.E2E_REPORT_IDS = JSON.stringify(seeded.reportIds);
    process.env.E2E_TEMPLATE_IDS = JSON.stringify(seeded.templateIds);
    process.env.E2E_STRATEGY_IDS = JSON.stringify(seeded.strategyIds);
}

async function waitForHealth(url: string): Promise<void> {
    const start = Date.now();
    const timeout = 60_000;
    while (Date.now() - start < timeout) {
        try {
            const res = await fetch(`${url}/providers`);
            if (res.ok) return;
        } catch {
            // not ready yet
        }
        await new Promise((r) => setTimeout(r, 1000));
    }
    throw new Error(`backend not ready after ${timeout}ms`);
}
