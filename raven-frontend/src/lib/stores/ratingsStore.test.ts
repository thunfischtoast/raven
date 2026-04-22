import { beforeEach, describe, expect, it } from "vitest";
import {
    addRatingItemToStore,
    clearRatings,
    getActiveRatingId,
    getDenyPopupVisible,
    getRatingItemForKey,
    getRatingItems,
    getRatings,
    loadRatingsForGeneration,
    setDenyPopupVisible,
    updateRatingInStore,
} from "./ratingsStore.svelte";
import { sampleRating } from "../../test/mocks/fixtures";

describe("ratingsStore", () => {
    beforeEach(() => {
        clearRatings();
        setDenyPopupVisible(false);
    });

    it("clearRatings resets ratings, items, and active id", () => {
        clearRatings();
        expect(getRatings()).toEqual([]);
        expect(getRatingItems()).toEqual([]);
        expect(getActiveRatingId()).toBeNull();
    });

    it("setDenyPopupVisible toggles the flag", () => {
        setDenyPopupVisible(true);
        expect(getDenyPopupVisible()).toBe(true);
    });

    it("loadRatingsForGeneration populates from API and selects the most recent", async () => {
        await loadRatingsForGeneration(1);
        expect(getRatings()).toHaveLength(1);
        expect(getActiveRatingId()).toBe(sampleRating.id);
    });

    it("updateRatingInStore patches a specific rating", async () => {
        await loadRatingsForGeneration(1);
        updateRatingInStore(sampleRating.id, { complete: true });
        expect(getRatings()[0].complete).toBe(true);
    });

    it("addRatingItemToStore appends and refreshes rating", async () => {
        await loadRatingsForGeneration(1);
        const newItem = {
            id: 10,
            value: "pneumonia",
            accepted: true,
            comments: "",
            created_at: "2026-04-01",
            key: "diagnosis",
            rating_id: sampleRating.id,
            revision: 1,
            deny_reason: "",
            correct_answer: "",
            created_from: "manual",
            has_source: false,
            correct_source: "",
        };
        await addRatingItemToStore(newItem);
        expect(getRatingItems()).toContainEqual(newItem);
    });

    it("getRatingItemForKey finds an item by rating_id + key", async () => {
        await loadRatingsForGeneration(1);
        const item = {
            id: 10,
            value: "pneumonia",
            accepted: true,
            comments: "",
            created_at: "2026-04-01",
            key: "diagnosis",
            rating_id: sampleRating.id,
            revision: 1,
            deny_reason: "",
            correct_answer: "",
            created_from: "manual",
            has_source: false,
            correct_source: "",
        };
        await addRatingItemToStore(item);
        expect(getRatingItemForKey(sampleRating.id, "diagnosis")).toBeDefined();
        expect(getRatingItemForKey(sampleRating.id, "severity")).toBeUndefined();
    });
});
