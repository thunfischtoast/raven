import { test, expect } from "@playwright/test";

test.use({ storageState: undefined });

/**
 * Scenario 05 - Autofill rating
 *
 * Prerequisites: scenario 02 created a rated generation for E2E_PAT001.
 * This scenario:
 *   1. Generates a second run on the same report (E2E_PAT001) using the seeded
 *      template + strategy + ollama + qwen2:0.5b
 *   2. Creates a new rating for this second generation
 *   3. Clicks Auto-Fill Rating
 *   4. Asserts at least one rating item is populated (accepted or rejected status visible)
 */
test("05 - autofill rating", async ({ page }) => {
    const reportIds: number[] = JSON.parse(process.env.E2E_REPORT_IDS || "[]");
    const templateIds: number[] = JSON.parse(process.env.E2E_TEMPLATE_IDS || "[]");
    const strategyIds: number[] = JSON.parse(process.env.E2E_STRATEGY_IDS || "[]");

    expect(reportIds.length).toBeGreaterThanOrEqual(1);
    expect(templateIds.length).toBeGreaterThanOrEqual(1);
    expect(strategyIds.length).toBeGreaterThanOrEqual(1);

    const reportId = reportIds[0];
    const templateId = templateIds[0];
    const strategyId = strategyIds[0];

    // --- 1. Navigate to app and select the report ---
    await page.goto("/");
    await expect(page.getByRole("tab", { name: "Generations" })).toBeVisible();

    // Navigate to Reports tab to select E2E_PAT001
    await page.getByRole("tab", { name: "Reports" }).click();
    await expect(page.getByRole("table", { name: "List of reports" })).toBeVisible({ timeout: 10_000 });

    const reportRow = page.getByRole("row").filter({ hasText: "E2E_PAT001" });
    await expect(reportRow).toBeVisible();
    await reportRow.getByRole("button", { name: "Select report" }).click();

    // Back to Generations tab
    await page.getByRole("tab", { name: "Generations" }).click();

    // Confirm the report is selected
    await expect(page.getByText(new RegExp(`Report \\(ID: ${reportId}\\)`))).toBeVisible();

    // --- 2. Select template, strategy, provider, model ---
    const templateSelect = page.getByTestId("template-select");
    await expect(templateSelect).toBeVisible();
    await templateSelect.selectOption({ value: String(templateId) });

    const strategySelect = page.getByTestId("strategy-select");
    await expect(strategySelect).toBeVisible();
    await strategySelect.selectOption({ value: String(strategyId) });

    const providerSelect = page.locator("#provider");
    await providerSelect.selectOption({ value: "ollama" });

    const modelSelect = page.locator("#model");
    await expect(modelSelect).toBeEnabled({ timeout: 10_000 });
    const modelName = process.env.RAVEN_E2E_MODEL || "qwen2:0.5b";
    await modelSelect.selectOption({ value: modelName });

    // --- 3. Trigger the second generation ---
    const generateButton = page.locator("#generate-button");
    await expect(generateButton).toBeEnabled();
    await generateButton.click();

    // Wait for generation to complete (up to 45 s)
    const spinner = page.locator("#loading-spinner");
    await expect(spinner).toBeHidden({ timeout: 45_000 });

    // Output should appear
    const resultRow = page.getByTestId("result-row").first();
    await expect(resultRow).toBeVisible({ timeout: 10_000 });

    // --- 4. Ensure user is set (may or may not be from scenario 02 due to fresh storage) ---
    // If no user is set, the Create Rating button still works but we set one to be safe.
    const setUserOrChangeBtn = page.getByRole("button", { name: /Set User|Change/ }).first();
    if (await setUserOrChangeBtn.isVisible({ timeout: 2_000 }).catch(() => false)) {
        await setUserOrChangeBtn.click();
        await expect(page.locator("#set-user-modal.uk-open")).toBeVisible({ timeout: 5_000 });
        const usernameInput = page.locator("#set-user-modal.uk-open").locator("#username");
        await usernameInput.clear();
        await usernameInput.fill("e2e-tester");
        await page.locator("#set-user-modal.uk-open").getByRole("button", { name: "Set User" }).click();
        await expect(page.locator("#set-user-modal.uk-open")).toBeHidden({ timeout: 5_000 });
    }

    // --- 5. Create a new rating for this generation ---
    const createRatingBtn = page.getByTestId("create-rating-btn");
    await expect(createRatingBtn).toBeEnabled({ timeout: 5_000 });
    await createRatingBtn.click();

    // Ratings table should appear and the new rating should be active
    const ratingsTable = page.locator("#ratings-list-2 table");
    await expect(ratingsTable).toBeVisible({ timeout: 5_000 });

    // Rating items (accept/deny buttons) should now be present
    await expect(page.locator('button[title="Accept"]').first()).toBeVisible({ timeout: 10_000 });

    // --- 6. Click Auto-Fill Rating ---
    const autofillBtn = page.getByTestId("autofill-rating-btn");
    await expect(autofillBtn).toBeEnabled({ timeout: 5_000 });
    await autofillBtn.click();

    // --- 7. Assert at least one rating item is now populated ---
    // After autofill, some items should show accepted (span.status.accepted) or
    // rejected (span.status.rejected) status instead of accept/deny buttons.
    const populatedItem = page
        .locator("span.status.accepted, span.status.rejected")
        .first();
    await expect(populatedItem).toBeVisible({ timeout: 10_000 });
});
