import { beforeEach, describe, expect, it } from "vitest";
import {
    getError,
    getProviders,
    getSelectedModel,
    getSelectedProvider,
    setError,
    setProviders,
    setSelectedModel,
    setSelectedProvider,
} from "./modelStore.svelte";

describe("modelStore", () => {
    beforeEach(() => {
        setProviders([]);
        setSelectedProvider("");
        setSelectedModel("");
    });

    it("setSelectedProvider stores the id and resets selected model", () => {
        setSelectedModel("llama3.2:3b");
        setSelectedProvider("ollama");
        expect(getSelectedProvider()).toBe("ollama");
        expect(getSelectedModel()).toBe("");
    });

    it("setSelectedModel stores the id", () => {
        setSelectedModel("llama3.2:3b");
        expect(getSelectedModel()).toBe("llama3.2:3b");
    });

    it("setProviders stores the list", () => {
        setProviders([{ id: "ollama", name: "Ollama", description: "", models: [] }]);
        expect(getProviders()).toHaveLength(1);
    });

    it("setError stores the message", () => {
        setError("boom");
        expect(getError()).toBe("boom");
    });
});
