import { test, expect } from "@playwright/test";

test.use({ storageState: undefined });

/**
 * Scenario 04 - Background task (collection generation)
 *
 * 1. Creates a collection named "E2E_Collection" via the Reports tab UI
 * 2. Adds both seeded reports to it via the "To collection..." dropdown
 * 3. Triggers a collection-wide generation via the backend API directly
 *    (there is no dedicated collection-generate UI in the frontend)
 * 4. Navigates to the Tasks tab
 * 5. Waits for the task to reach "COMPLETED" status (timeout: 180s)
 */
test("04 - background task collection generation", async ({ page, request }) => {
    const BACKEND_URL = process.env.RAVEN_BACKEND_URL || "http://localhost:8001";
    const reportIds: number[] = JSON.parse(process.env.E2E_REPORT_IDS || "[]");
    const templateIds: number[] = JSON.parse(process.env.E2E_TEMPLATE_IDS || "[]");
    const strategyIds: number[] = JSON.parse(process.env.E2E_STRATEGY_IDS || "[]");

    expect(reportIds.length).toBeGreaterThanOrEqual(2);
    expect(templateIds.length).toBeGreaterThanOrEqual(1);
    expect(strategyIds.length).toBeGreaterThanOrEqual(1);

    // --- 1. Navigate to Reports tab ---
    await page.goto("/");
    await page.getByRole("tab", { name: "Reports" }).click();
    await expect(page.getByRole("table", { name: "List of reports" })).toBeVisible({ timeout: 10_000 });

    // --- 2. Create a new collection "E2E_Collection" ---
    const collectionNameInput = page.getByTestId("new-collection-name");
    await expect(collectionNameInput).toBeVisible();
    await collectionNameInput.fill("E2E_Collection");

    const createCollectionBtn = page.getByTestId("create-collection-btn");
    await createCollectionBtn.click();

    // Verify the new collection appears in the collections table
    const collectionTable = page.getByRole("table", { name: "Collection list" });
    await expect(collectionTable).toBeVisible({ timeout: 5_000 });
    const collectionRow = collectionTable.getByRole("row").filter({ hasText: "E2E_Collection" });
    await expect(collectionRow).toBeVisible({ timeout: 5_000 });

    // Extract the collection ID from the first cell of the row
    const collectionIdText = await collectionRow.getByRole("cell").first().textContent();
    const collectionId = parseInt(collectionIdText?.trim() || "0", 10);
    expect(collectionId).toBeGreaterThan(0);

    // --- 3. Add both seeded reports to the collection ---
    for (const reportId of [reportIds[0], reportIds[1]]) {
        // Find the report row by its ID (first cell)
        const reportRow = page
            .getByRole("table", { name: "List of reports" })
            .getByRole("row")
            .filter({ hasText: new RegExp(`\\b${reportId}\\b`) });

        // Click the "To collection..." dropdown button for this report
        const toCollectionBtn = reportRow.getByRole("button", { name: "Sammlung auswählen" });
        await toCollectionBtn.click();

        // In the dropdown, click the E2E_Collection option (an anchor with the collection name)
        // The dropdown renders inside a `div[uk-dropdown]` sibling
        const dropdown = reportRow.locator("div[uk-dropdown]");
        await dropdown.getByText("E2E_Collection").click();

        // Small wait for the UI to update (optimistic update via store)
        await page.waitForTimeout(500);
    }

    // --- 4. Trigger collection-wide generation via API ---
    const modelName = process.env.RAVEN_E2E_MODEL || "qwen2:0.5b";

    const genResponse = await request.post(
        `${BACKEND_URL}/generations/collections/${collectionId}`,
        {
            data: {
                collection_id: collectionId,
                template_id: templateIds[0],
                prompting_id: strategyIds[0],
                provider: "ollama",
                model: modelName,
                skip_existing: false,
            },
        }
    );
    expect(genResponse.ok()).toBeTruthy();
    const genData = await genResponse.json();
    const taskId: string = genData.task_id;
    expect(taskId).toBeTruthy();

    // --- 5. Navigate to Tasks tab and wait for completion ---
    await page.getByRole("tab", { name: "Tasks" }).click();

    // The Tasks table should appear
    await expect(page.getByRole("heading", { name: "Background Tasks" })).toBeVisible();

    // Wait up to 180 s for the task row to show COMPLETED status.
    // The TasksView auto-refreshes every 5 s while tasks are running.
    await expect(async () => {
        // Reload the tasks by clicking the Refresh button (also triggers loadTasks)
        const refreshBtn = page.getByRole("button", { name: /Refresh/ });
        if (await refreshBtn.isVisible()) {
            await refreshBtn.click();
        }

        // Look for a row that contains the short task ID prefix and "COMPLETED"
        const taskIdPrefix = taskId.substring(0, 8);
        const taskRow = page.getByRole("row").filter({ hasText: taskIdPrefix });
        await expect(taskRow).toBeVisible();

        const statusCell = taskRow.locator("span.uk-label");
        await expect(statusCell).toHaveText("COMPLETED");
    }).toPass({ timeout: 180_000, intervals: [5_000] });
});
