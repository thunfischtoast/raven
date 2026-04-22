import { loadRatingsForGeneration } from "./ratingsStore.svelte";
import { setActiveBefundtext, loadBefundtexte } from "./reportStore.svelte";

export interface Generation {
    prompt_eval_duration: number;
    eval_duration: number;
    input_text: string;
    response: string;
    result_parsed: string;
    provider: string;
    template_id: number;
    id: number;
    load_duration: number;
    total_duration: number;
    prompt_eval_count: number;
    eval_count: number;
    template: string;
    prompt: string;
    validation_success: boolean;
    model: string;
    report_id: number;
    created_at: string;
    options: string;
}

export interface GenerationResponse {
    result_parsed: Record<string, { value: any; source: any }>; // New structure
    result_parsed_raw: Record<string, any>; // Original flat structure
    generation: Generation;
}

let currentGeneration = $state<Generation | null>(null);
let loading = $state(false);
let error = $state<string | null>(null);
let hoveredValue = $state<string | null>(null);
let highlightAllActive = $state(false);
let hideEmptyRowsActive = $state(false);
const keyColorMap = $state(new Map<string, string>());

export function getCurrentGeneration() {
    return currentGeneration;
}

export function setCurrentGeneration(generation: Generation | null) {
    currentGeneration = generation;
}

export function getHoveredValue() {
    return hoveredValue;
}

export function setHoveredValue(value: string | null) {
    hoveredValue = value;
}

export function getHighlightAllActive() {
    return highlightAllActive;
}

export function setHighlightAllActive(active: boolean) {
    highlightAllActive = active;
    if (active && currentGeneration) {
        generateKeyColors();
    } else {
        keyColorMap.clear();
    }
}

export function getHideEmptyRowsActive() {
    return hideEmptyRowsActive;
}

export function setHideEmptyRowsActive(active: boolean) {
    hideEmptyRowsActive = active;
}

export function getKeyColorMap() {
    return keyColorMap;
}

function generateKeyColors() {
    if (!currentGeneration?.result_parsed) return;

    try {
        const parsed =
            typeof currentGeneration.result_parsed === "string"
                ? JSON.parse(currentGeneration.result_parsed)
                : currentGeneration.result_parsed;

        const keys = getAllKeys(parsed);
        keyColorMap.clear();

        keys.forEach((key, index) => {
            keyColorMap.set(key, generateColor(index));
        });
    } catch (e) {
        console.error("Failed to generate key colors:", e);
    }
}

function getAllKeys(obj: any, prefix = ""): string[] {
    const result: string[] = [];

    for (const [key, valueObj] of Object.entries(obj)) {
        const fullKey = prefix ? `${prefix}.${key}` : key;

        if (valueObj && typeof valueObj === "object" && valueObj.value !== undefined) {
            // This is the new structure with value/source
            if (
                valueObj.value &&
                typeof valueObj.value === "object" &&
                !Array.isArray(valueObj.value)
            ) {
                result.push(...getAllKeys(valueObj.value, fullKey));
            } else {
                result.push(fullKey);
            }
        } else if (valueObj && typeof valueObj === "object" && !Array.isArray(valueObj)) {
            // This is a nested object, recurse
            result.push(...getAllKeys(valueObj, fullKey));
        } else {
            result.push(fullKey);
        }
    }

    return result;
}

function generateColor(index: number): string {
    const hue = (index * 137.508) % 360; // Golden angle approximation
    const saturation = 70;
    const lightness = 85;
    return hslToHex(hue, saturation, lightness);
}

function hslToHex(h: number, s: number, l: number): string {
    l /= 100;
    const a = (s * Math.min(l, 1 - l)) / 100;
    const f = (n: number) => {
        const k = (n + h / 30) % 12;
        const color = l - a * Math.max(Math.min(k - 3, 9 - k, 1), -1);
        return Math.round(255 * color)
            .toString(16)
            .padStart(2, "0");
    };
    return `#${f(0)}${f(8)}${f(4)}`;
}

import { API_BASE_URL } from "../config";

export async function loadGeneration(id: number) {
    loading = true;
    error = null;
    currentGeneration = null;

    try {
        const response = await fetch(`${API_BASE_URL}/generations/${id}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data: GenerationResponse = await response.json();
        currentGeneration = data.generation;
        if (currentGeneration.report_id) {
            setActiveBefundtext(currentGeneration.report_id);
        }
        // Store the new structured result_parsed
        currentGeneration.result_parsed = data.result_parsed;
        await loadRatingsForGeneration(id);
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load generation";
        console.error("Error loading generation:", e);
        currentGeneration = null;
    } finally {
        loading = false;
    }
}
