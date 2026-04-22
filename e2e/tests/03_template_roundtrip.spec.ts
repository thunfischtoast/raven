import { test, expect } from "@playwright/test";

test.use({ storageState: undefined });

/**
 * Scenario 03 - Template round-trip
 *
 * 1. Navigates to the Templates tab
 * 2. Creates a new template "E2E_RoundTrip" with a simple schema containing
 *    `finding` and `finding__source` fields via the raw JSON form
 * 3. Verifies the template appears in the list
 * 4. Clicks "Show template" and verifies the schema properties are preserved
 */
test("03 - template round-trip", async ({ page }) => {
    const templateName = "E2E_RoundTrip";
    const schema = {
        title: "E2E_RoundTrip",
        type: "object",
        properties: {
            finding: {
                type: "string",
                description: "Primary finding",
            },
            finding__source: {
                type: "string",
                description: "Source sentence",
            },
        },
    };

    // --- 1. Navigate to Templates tab ---
    await page.goto("/");
    await expect(page.getByRole("tab", { name: "Templates" })).toBeVisible();
    await page.getByRole("tab", { name: "Templates" }).click();

    // The template table should be visible
    await expect(page.getByRole("table").first()).toBeVisible({ timeout: 10_000 });

    // --- 2. Open the raw JSON create form ---
    // "Create new template" button toggles the raw JSON form (not the editor)
    const createBtn = page.getByRole("button", { name: "Create new template" });
    await expect(createBtn).toBeVisible();
    await createBtn.click();

    // The form with name + schema textarea should appear
    const nameInput = page.locator("#template-name");
    await expect(nameInput).toBeVisible({ timeout: 5_000 });

    await nameInput.fill(templateName);

    const schemaTextarea = page.locator("#template-schema");
    await schemaTextarea.fill(JSON.stringify(schema, null, 2));

    // Submit
    await page.getByRole("button", { name: "Create template", exact: true }).click();

    // --- 3. Verify the template appears in the list ---
    // The form should close after successful creation
    await expect(nameInput).toBeHidden({ timeout: 5_000 });

    // Find the row with the new template name
    const templateRow = page.getByRole("row").filter({ hasText: templateName });
    await expect(templateRow).toBeVisible({ timeout: 10_000 });

    // --- 4. Click "Show template" and verify schema is preserved ---
    await templateRow.getByRole("button", { name: "Show template" }).click();

    // A section with Raw JSON Schema and Readable version should appear
    const rawJsonSection = page.locator("pre").filter({ hasText: "finding" }).first();
    await expect(rawJsonSection).toBeVisible({ timeout: 5_000 });

    // The raw JSON should contain our fields
    const rawJsonText = await rawJsonSection.textContent();
    expect(rawJsonText).toContain("finding");
    expect(rawJsonText).toContain("finding__source");
});
