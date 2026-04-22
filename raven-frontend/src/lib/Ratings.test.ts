import { render } from "@testing-library/svelte";
import { describe, expect, it } from "vitest";
import Ratings from "./Ratings.svelte";

describe("Ratings", () => {
    it("renders without error when no generation is selected", async () => {
        render(Ratings);
        await new Promise((r) => setTimeout(r, 10));
        expect(document.body.textContent).not.toBe("");
    });
});
