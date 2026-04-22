import { render, screen } from "@testing-library/svelte";
import { describe, expect, it } from "vitest";
import MainView from "./MainView.svelte";

describe("MainView", () => {
    it("renders without crashing", () => {
        render(MainView);
        expect(document.body.textContent).not.toBe("");
    });

    it("does not throw on async mount effects", async () => {
        const { unmount } = render(MainView);
        await new Promise((r) => setTimeout(r, 10));
        unmount();
    });
});
