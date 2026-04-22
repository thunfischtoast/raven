import { beforeEach, describe, expect, it } from "vitest";
import {
    getCurrentTemplateText,
    getSelectedTemplate,
    getTemplateMode,
    getTemplates,
    getTemplateString,
    setSelectedTemplate,
    setTemplateMode,
    setTemplates,
    setTemplateString,
} from "./templateStore.svelte";
import { sampleTemplate } from "../../test/mocks/fixtures";

describe("templateStore", () => {
    beforeEach(() => {
        setTemplateMode("predefined");
        setTemplates([]);
        setSelectedTemplate(null);
        setTemplateString("");
    });

    it("setTemplateMode updates mode and persists to localStorage", () => {
        setTemplateMode("custom");
        expect(getTemplateMode()).toBe("custom");
        expect(localStorage.getItem("templateMode")).toBe("custom");
    });

    it("setTemplates replaces the template list", () => {
        setTemplates([sampleTemplate]);
        expect(getTemplates()).toEqual([sampleTemplate]);
    });

    it("setSelectedTemplate stores the id", () => {
        setSelectedTemplate(42);
        expect(getSelectedTemplate()).toBe(42);
    });

    it("getCurrentTemplateText returns the custom string in custom mode", () => {
        setTemplateMode("custom");
        setTemplateString("raw-json");
        expect(getCurrentTemplateText()).toBe("raw-json");
    });

    it("getCurrentTemplateText returns the selected template JSON in predefined mode", () => {
        setTemplateMode("predefined");
        setTemplates([sampleTemplate]);
        setSelectedTemplate(sampleTemplate.id);
        const text = getCurrentTemplateText();
        expect(JSON.parse(text)).toEqual(sampleTemplate.schema_model_json);
    });

    it("getCurrentTemplateText returns empty string when no selection in predefined mode", () => {
        setTemplateMode("predefined");
        setSelectedTemplate(null);
        expect(getCurrentTemplateText()).toBe("");
    });
});
