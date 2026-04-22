import { beforeEach, describe, expect, it } from "vitest";
import {
    clearFilters,
    getFilters,
    getPagination,
    getSortIndicator,
    setFilters,
    setPagination,
    setSortBy,
} from "./generationListStore.svelte";

describe("generationListStore", () => {
    beforeEach(() => {
        clearFilters();
        setPagination({ currentPage: 1, totalItems: 0, itemsPerPage: 50 });
    });

    it("setPagination merges partial updates", () => {
        setPagination({ totalItems: 100 });
        expect(getPagination()).toEqual({
            currentPage: 1,
            totalItems: 100,
            itemsPerPage: 50,
        });
    });

    it("setFilters merges partial updates", () => {
        setFilters({ provider: "ollama", model: "llama3.2:3b" });
        expect(getFilters().provider).toBe("ollama");
        expect(getFilters().model).toBe("llama3.2:3b");
        expect(getFilters().only_incomplete).toBe(false);
    });

    it("setSortBy cycles desc -> asc -> natural -> desc", () => {
        setSortBy("created_at");
        expect(getFilters().sort_by).toBe("created_at");
        expect(getFilters().sort_order).toBe("desc");

        setSortBy("created_at");
        expect(getFilters().sort_order).toBe("asc");

        setSortBy("created_at");
        expect(getFilters().sort_order).toBe("natural");
        expect(getFilters().sort_by).toBeUndefined();

        setSortBy("created_at");
        expect(getFilters().sort_order).toBe("desc");
    });

    it("setSortBy on a new field starts with desc", () => {
        setSortBy("model");
        setSortBy("provider");
        expect(getFilters().sort_by).toBe("provider");
        expect(getFilters().sort_order).toBe("desc");
    });

    it("getSortIndicator returns arrow only for the active sort field", () => {
        setSortBy("created_at");
        expect(getSortIndicator("created_at")).toBe(" ↓");
        expect(getSortIndicator("model")).toBe("");
        setSortBy("created_at");
        expect(getSortIndicator("created_at")).toBe(" ↑");
    });

    it("clearFilters resets to defaults", () => {
        setFilters({ provider: "ollama" });
        clearFilters();
        expect(getFilters()).toEqual({ only_incomplete: false, sort_order: "desc" });
    });
});
