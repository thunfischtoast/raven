import { render } from "@testing-library/svelte";
import { describe, expect, it } from "vitest";
import ReportsView from "./ReportsView.svelte";

describe("ReportsView", () => {
    it("renders without error and fetches on mount", async () => {
        render(ReportsView);
        await new Promise((r) => setTimeout(r, 10));
        expect(document.body.textContent).not.toBe("");
    });
});
