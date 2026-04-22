import { test, expect } from "@playwright/test";

test.use({ storageState: undefined });

/**
 * Scenario 02 - Rate: accept first item, deny second item
 *
 * Prerequisites: scenario 01 created a generation for E2E_PAT001.
 * This scenario:
 *   1. Opens the most recent generation from the generations list
 *   2. Sets user name to "e2e-tester" via the UserComponent modal
 *   3. Creates a new rating
 *   4. Accepts the first rating item
 *   5. Denies the second rating item with a reason
 *   6. Verifies both items are saved (accept = green ✓, deny = red ✗)
 */
test("02 - rate accept and deny", async ({ page }) => {
    // --- 1. Navigate to app and open the most recent generation ---
    await page.goto("/");
    await expect(page.getByRole("tab", { name: "Generations" })).toBeVisible();

    // The GenerationsList auto-loads on mount. Wait for at least one row.
    const generationsTable = page.locator(".uk-table.uk-table-small.uk-table-divider").first();
    await expect(generationsTable).toBeVisible({ timeout: 15_000 });

    // Click the first row in the generations table (most recent if sorted by ID desc)
    const firstGenRow = generationsTable.locator("tbody tr").first();
    await expect(firstGenRow).toBeVisible({ timeout: 10_000 });
    await firstGenRow.click();

    // After clicking, the output panel should show result rows
    const resultRow = page.getByTestId("result-row").first();
    await expect(resultRow).toBeVisible({ timeout: 10_000 });

    // --- 2. Set user name to "e2e-tester" ---
    // The UserComponent is in the top-right of the navbar.
    // If no user is set it shows "Set User" button; if already set it shows "Change".
    const userSetButton = page.getByRole("button", { name: /Set User|Change/ }).first();
    await userSetButton.click();

    // The UIkit modal should open
    await expect(page.locator("#set-user-modal.uk-open")).toBeVisible({ timeout: 5_000 });

    const usernameInput = page.locator("#set-user-modal.uk-open").locator("#username");
    await usernameInput.clear();
    await usernameInput.fill("e2e-tester");

    await page.locator("#set-user-modal.uk-open").getByRole("button", { name: "Set User" }).click();

    // Modal closes after setting user
    await expect(page.locator("#set-user-modal.uk-open")).toBeHidden({ timeout: 5_000 });

    // Confirm user name is displayed in navbar
    await expect(page.getByText("e2e-tester")).toBeVisible();

    // --- 3. Create a new rating ---
    const createRatingBtn = page.getByTestId("create-rating-btn");
    await expect(createRatingBtn).toBeEnabled({ timeout: 5_000 });
    await createRatingBtn.click();

    // A new row should appear in the ratings table and become active (highlighted)
    const ratingsTable = page.locator("#ratings-list-2 table");
    await expect(ratingsTable).toBeVisible({ timeout: 5_000 });

    // Rating items (accept/deny buttons) should now be visible
    // Each TableRow renders a RatingItem when activeRatingId is set.
    // Accept button has title="Accept", deny button has title="Reject"
    const acceptButtons = page.locator('button[title="Accept"]');
    await expect(acceptButtons.first()).toBeVisible({ timeout: 10_000 });

    // --- 4. Accept the first rating item ---
    await acceptButtons.first().click();

    // The first item should now show green ✓ (span.status.accepted)
    const acceptedStatus = page.locator("span.status.accepted").first();
    await expect(acceptedStatus).toBeVisible({ timeout: 5_000 });

    // --- 5. Deny the second rating item ---
    const rejectButtons = page.locator('button[title="Reject"]');
    await expect(rejectButtons.first()).toBeVisible({ timeout: 5_000 });
    await rejectButtons.first().click();

    // The deny popup appears (role="dialog", aria-label="Deny reason selection")
    const denyPopup = page.getByRole("dialog", { name: "Deny reason selection" });
    await expect(denyPopup).toBeVisible({ timeout: 5_000 });

    // Select a reason - click the first reason option button ("Erroneous")
    const firstReasonBtn = denyPopup.locator("button.reason-option").first();
    await expect(firstReasonBtn).toBeVisible();
    await firstReasonBtn.click();

    // Confirm the denial (button text "Bestätigen")
    const confirmBtn = denyPopup.getByRole("button", { name: /Bestätigen/ });
    await expect(confirmBtn).toBeEnabled();
    await confirmBtn.click();

    // The popup should close
    await expect(denyPopup).toBeHidden({ timeout: 5_000 });

    // --- 6. Verify both items are saved ---
    // At least one accepted (green) and one rejected (red) status should be visible
    await expect(page.locator("span.status.accepted")).toHaveCount(1, { timeout: 5_000 });
    await expect(page.locator("span.status.rejected")).toHaveCount(1, { timeout: 5_000 });
});
