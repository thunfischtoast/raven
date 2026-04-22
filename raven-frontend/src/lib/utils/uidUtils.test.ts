import { describe, expect, it } from "vitest";
import { generateUid } from "./uidUtils.svelte";

describe("generateUid", () => {
    it("returns a non-empty string", () => {
        const uid = generateUid();
        expect(typeof uid).toBe("string");
        expect(uid.length).toBeGreaterThan(0);
    });

    it("generates different ids on successive calls", () => {
        const a = generateUid();
        const b = generateUid();
        expect(a).not.toBe(b);
    });

    it("uses base-36 characters only", () => {
        const uid = generateUid();
        expect(uid).toMatch(/^[a-z0-9]+$/);
    });
});
