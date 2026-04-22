import { test, expect } from "@playwright/test";

test.use({ storageState: undefined });

/**
 * Scenario 01 - Generate happy path
 *
 * Uses the seeded E2E_PAT001 report, E2E_BasicReport template, E2E_Basic strategy,
 * Ollama provider and qwen2:0.5b model. Triggers a generation and asserts that the
 * output result table appears with at least one row.
 *
 * Data dependencies: none (first scenario).
 */
test("01 - generate happy path", async ({ page }) => {
    const BACKEND_URL = process.env.RAVEN_BACKEND_URL || "http://localhost:8001";
    const reportIds: number[] = JSON.parse(process.env.E2E_REPORT_IDS || "[]");
    const templateIds: number[] = JSON.parse(process.env.E2E_TEMPLATE_IDS || "[]");
    const strategyIds: number[] = JSON.parse(process.env.E2E_STRATEGY_IDS || "[]");

    // Expect seeded data to be present
    expect(reportIds.length).toBeGreaterThanOrEqual(1);
    expect(templateIds.length).toBeGreaterThanOrEqual(1);
    expect(strategyIds.length).toBeGreaterThanOrEqual(1);

    const reportId = reportIds[0]; // E2E_PAT001
    const templateId = templateIds[0]; // E2E_BasicReport
    const strategyId = strategyIds[0]; // E2E_Basic strategy

    // --- 1. Navigate to app ---
    await page.goto("/");

    // Wait for the nav to load: "Generations" tab should be visible
    await expect(page.getByRole("tab", { name: "Generations" })).toBeVisible();

    // --- 2. Navigate to Reports tab to select the seeded report ---
    await page.getByRole("tab", { name: "Reports" }).click();

    // Wait for the reports table to appear
    await expect(page.getByRole("table", { name: "List of reports" })).toBeVisible();

    // Find the row matching our report ID and click "Select"
    // The patient_id for E2E_PAT001 is shown in the table; locate by text in that row
    const reportRow = page.getByRole("row").filter({ hasText: "E2E_PAT001" });
    await expect(reportRow).toBeVisible();
    await reportRow.getByRole("button", { name: "Select report" }).click();

    // --- 3. Go back to Generations tab ---
    await page.getByRole("tab", { name: "Generations" }).click();

    // The report heading should now show the selected report ID
    await expect(
        page.getByText(new RegExp(`Report \\(ID: ${reportId}\\)`))
    ).toBeVisible();

    // --- 4. Select the E2E_BasicReport template ---
    // The Template card is in the left panel of the MainView (Input component)
    // Template mode defaults to "predefined"; select by data-testid
    const templateSelect = page.getByTestId("template-select");
    await expect(templateSelect).toBeVisible();
    await templateSelect.selectOption({ value: String(templateId) });

    // --- 5. Select the E2E_Basic strategy ---
    const strategySelect = page.getByTestId("strategy-select");
    await expect(strategySelect).toBeVisible();
    await strategySelect.selectOption({ value: String(strategyId) });

    // --- 6. Select Ollama provider and qwen2:0.5b model ---
    const providerSelect = page.locator("#provider");
    await expect(providerSelect).toBeVisible();
    await providerSelect.selectOption({ value: "ollama" });

    // After selecting ollama, model options should populate
    const modelSelect = page.locator("#model");
    await expect(modelSelect).toBeEnabled({ timeout: 10_000 });

    const modelName = process.env.RAVEN_E2E_MODEL || "qwen2:0.5b";
    await modelSelect.selectOption({ value: modelName });

    // --- 7. Click Generate ---
    const generateButton = page.locator("#generate-button");
    await expect(generateButton).toBeEnabled();
    await generateButton.click();

    // Wait for spinner to disappear (generation may take up to 45 s)
    const spinner = page.locator("#loading-spinner");
    // spinner hidden attribute is set when done
    await expect(spinner).toBeHidden({ timeout: 45_000 });

    // --- 8. Assert result table has at least one row ---
    const resultRow = page.getByTestId("result-row").first();
    await expect(resultRow).toBeVisible({ timeout: 10_000 });
});
