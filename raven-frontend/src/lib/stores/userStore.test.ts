import { beforeEach, describe, expect, it } from "vitest";
import { clearUser, getUser, setUser } from "./userStore.svelte";

describe("userStore", () => {
    beforeEach(() => {
        clearUser();
    });

    it("returns null when no user is set", () => {
        expect(getUser()).toBeNull();
    });

    it("setUser stores the name and persists to localStorage", () => {
        setUser("alice");
        expect(getUser()).toEqual({ name: "alice" });
        expect(localStorage.getItem("currentUser")).toBe(JSON.stringify({ name: "alice" }));
    });

    it("clearUser resets state and removes from localStorage", () => {
        setUser("alice");
        clearUser();
        expect(getUser()).toBeNull();
        expect(localStorage.getItem("currentUser")).toBeNull();
    });
});
