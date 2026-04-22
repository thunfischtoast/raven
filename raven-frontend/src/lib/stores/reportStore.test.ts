import { beforeEach, describe, expect, it } from "vitest";
import {
    CUSTOM_BEFUNDTEXT_ID,
    getActiveBefundtextId,
    getBefundtext,
    getCurrentPage,
    getPageSize,
    getTotalItems,
    getTotalPages,
    setActiveBefundtextId,
    setBefundtext,
    setError,
} from "./reportStore.svelte";

describe("reportStore", () => {
    beforeEach(() => {
        // setBefundtext sets activeBefundtextId = CUSTOM_BEFUNDTEXT_ID as a side effect,
        // so call setActiveBefundtextId(null) after to achieve a clean null state.
        setBefundtext("");
        setActiveBefundtextId(null);
        setError(null);
    });

    it("setBefundtext switches to custom mode", () => {
        setBefundtext("custom report text");
        expect(getBefundtext()).toBe("custom report text");
        expect(getActiveBefundtextId()).toBe(CUSTOM_BEFUNDTEXT_ID);
    });

    it("setActiveBefundtextId stores the id directly", () => {
        setActiveBefundtextId(7);
        expect(getActiveBefundtextId()).toBe(7);
    });

    it("pagination defaults are currentPage=1 pageSize=10 total=0", () => {
        expect(getCurrentPage()).toBe(1);
        expect(getPageSize()).toBe(10);
        expect(getTotalItems()).toBe(0);
        expect(getTotalPages()).toBe(0);
    });
});
