import { beforeEach, describe, expect, it } from "vitest";
import {
    getPromptingStrategies,
    getSelectedPromptingStrategy,
    loadPromptingStrategies,
    setError,
    setPromptingStrategies,
    setSelectedPromptingStrategy,
} from "./promptingStrategyStore.svelte";
import { samplePromptingStrategy } from "../../test/mocks/fixtures";

describe("promptingStrategyStore", () => {
    beforeEach(() => {
        setPromptingStrategies([]);
        setSelectedPromptingStrategy(null);
        setError(null);
    });

    it("setSelectedPromptingStrategy stores the id", () => {
        setSelectedPromptingStrategy(2);
        expect(getSelectedPromptingStrategy()).toBe(2);
    });

    it("setPromptingStrategies replaces the list", () => {
        setPromptingStrategies([samplePromptingStrategy]);
        expect(getPromptingStrategies()).toEqual([samplePromptingStrategy]);
    });

    it("loadPromptingStrategies populates from API", async () => {
        await loadPromptingStrategies();
        expect(getPromptingStrategies()).toHaveLength(1);
        expect(getPromptingStrategies()[0].id).toBe(samplePromptingStrategy.id);
    });
});
