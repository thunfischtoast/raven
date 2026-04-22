import { beforeEach, describe, expect, it } from "vitest";
import { sampleGeneration } from "../../test/mocks/fixtures";
import {
    getCurrentGeneration,
    getHideEmptyRowsActive,
    getHighlightAllActive,
    getHoveredValue,
    getKeyColorMap,
    loadGeneration,
    setCurrentGeneration,
    setHideEmptyRowsActive,
    setHighlightAllActive,
    setHoveredValue,
} from "./generationStore.svelte";

describe("generationStore", () => {
    beforeEach(() => {
        setCurrentGeneration(null);
        setHoveredValue(null);
        setHighlightAllActive(false);
        setHideEmptyRowsActive(false);
    });

    it("setCurrentGeneration stores the value", () => {
        const g = { id: 99 } as any;
        setCurrentGeneration(g);
        expect(getCurrentGeneration()).toStrictEqual(g);
    });

    it("setHoveredValue stores a hovered key", () => {
        setHoveredValue("diagnosis");
        expect(getHoveredValue()).toBe("diagnosis");
    });

    it("setHighlightAllActive(false) clears the color map", () => {
        setHighlightAllActive(true);
        setHighlightAllActive(false);
        expect(getHighlightAllActive()).toBe(false);
        expect(getKeyColorMap().size).toBe(0);
    });

    it("setHideEmptyRowsActive toggles flag", () => {
        setHideEmptyRowsActive(true);
        expect(getHideEmptyRowsActive()).toBe(true);
        setHideEmptyRowsActive(false);
        expect(getHideEmptyRowsActive()).toBe(false);
    });

    it("loadGeneration fetches and populates currentGeneration", async () => {
        await loadGeneration(1);
        const gen = getCurrentGeneration();
        expect(gen).not.toBeNull();
        expect(gen!.id).toBe(1);
        expect(gen!.result_parsed).toEqual(sampleGeneration.result_parsed);
    });
});
