import { describe, expect, it } from "vitest";
import { convertFHIRToPydantic } from "./fhirConverter";

describe("convertFHIRToPydantic", () => {
    it("produces an object schema with title and description", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            title: "My Questionnaire",
            description: "desc",
        });
        expect(out.type).toBe("object");
        expect(out.title).toBe("My Questionnaire");
        expect(out.description).toBe("desc");
        expect(out.properties).toEqual({});
    });

    it("falls back to default title/description when absent", () => {
        const out = convertFHIRToPydantic({ resourceType: "Questionnaire" });
        expect(out.title).toBe("FHIR Questionnaire");
        expect(out.description).toBe("");
    });

    it("maps string items to properties", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            item: [{ linkId: "q1", text: "Diagnosis?", type: "string", required: true }],
        });
        expect(out.properties.q1).toEqual({
            title: "Diagnosis?",
            description: "Diagnosis?",
            type: "string",
        });
        expect(out.required).toContain("q1");
    });

    it("maps integer items", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            item: [{ linkId: "age", text: "Age", type: "integer" }],
        });
        expect(out.properties.age.type).toBe("integer");
        expect(out.required).not.toContain("age");
    });

    it("maps choice items to string with enum of valueCoding.code", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            item: [
                {
                    linkId: "severity",
                    text: "Severity",
                    type: "choice",
                    answerOption: [
                        { valueCoding: { code: "mild", display: "Mild" } },
                        { valueCoding: { code: "severe", display: "Severe" } },
                    ],
                },
            ],
        });
        expect(out.properties.severity.type).toBe("string");
        expect(out.properties.severity.enum).toEqual(["mild", "severe"]);
    });

    it("falls back to valueString / valueInteger for choice codes", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            item: [
                {
                    linkId: "x",
                    text: "X",
                    type: "choice",
                    answerOption: [{ valueString: "a" }, { valueInteger: 7 }],
                },
            ],
        });
        expect(out.properties.x.enum).toEqual(["a", "7"]);
    });

    it("maps unknown item types to string", () => {
        const out = convertFHIRToPydantic({
            resourceType: "Questionnaire",
            item: [{ linkId: "w", text: "W", type: "boolean" as any }],
        });
        expect(out.properties.w.type).toBe("string");
    });
});
