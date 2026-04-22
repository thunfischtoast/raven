import { convertFHIRToPydantic } from "../utils/fhirConverter";

export interface Template {
    id: number;
    name: string;
    schema_model_json: any;
    created_at: string;
    updated_at: string;
}

let templateMode = $state<"predefined" | "custom">(
    (localStorage.getItem("templateMode") as "predefined" | "custom") || "predefined",
);

let editorSchemaPreview = $state<string | null>(null);
let selectedTemplate = $state<number | null>(null);
let templates = $state<Template[]>([]);
let loading = $state(true);
let error = $state<string | null>(null);
let templateString = $state("");

export function getTemplateMode() {
    return templateMode;
}

export function getSelectedTemplate() {
    return selectedTemplate;
}

export function getTemplates() {
    return templates;
}

export function getLoading() {
    return loading;
}

export function getError() {
    return error;
}

export function setError(err: string | null) {
    error = err;
}

export function getTemplateString() {
    return templateString;
}

export function setTemplates(newTemplates: Template[]) {
    templates = newTemplates;
}

export function setSelectedTemplate(id: number | null) {
    selectedTemplate = id;
}

export function setTemplateMode(mode: "predefined" | "custom") {
    templateMode = mode;
    localStorage.setItem("templateMode", mode);
}

export function setTemplateString(text: string) {
    templateString = text;
}

export function getCurrentTemplateText() {
    if (templateMode === "custom") {
        return templateString;
    } else {
        const selected = templates.find((t) => t.id === selectedTemplate);
        return selected ? JSON.stringify(selected.schema_model_json, null, 2) : "";
    }
}

export interface CreateTemplatePayload {
    name: string;
    model_schema: any;
}

export async function importFHIRQuestionnaire(name: string, fhirJson: any) {
    loading = true;
    error = null;
    try {
        if (fhirJson.resourceType !== "Questionnaire") {
            throw new Error("Invalid FHIR Questionnaire format");
        }

        const template: CreateTemplatePayload = {
            name: name,
            model_schema: convertFHIRToPydantic(fhirJson),
        };

        await createTemplate(template);
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to import FHIR Questionnaire";
        throw e;
    }
}

import { API_BASE_URL } from "../config";

export async function createTemplate(template: CreateTemplatePayload) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/template`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(template),
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadTemplates(); // Reload the templates list
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to create template";
    }
}

export function setEditorSchemaPreview(schema: any) {
    editorSchemaPreview = JSON.stringify(schema, null, 2);
}

export function getEditorSchemaPreview() {
    return editorSchemaPreview;
}

export async function deleteTemplate(id: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/template/${id}`, {
            method: "DELETE",
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadTemplates(); // Reload the templates list
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to delete template";
    }
}

export async function loadTemplates() {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/templates`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        templates = await response.json();
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load templates";
        loading = false;
    }
}
