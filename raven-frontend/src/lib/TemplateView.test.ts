import { render } from "@testing-library/svelte";
import { describe, expect, it } from "vitest";
import TemplateView from "./TemplateView.svelte";

describe("TemplateView", () => {
    it("renders without error", async () => {
        render(TemplateView);
        await new Promise((r) => setTimeout(r, 10));
        expect(document.body.textContent).not.toBe("");
    });
});
