import { API_BASE_URL } from "../config";

export interface PromptingStrategy {
    id: number;
    name: string;
    filename: string;
    description: string;
    created_at: string;
    updated_at: string;
}

let selectedPromptingStrategy = $state<number | null>(2); // Default to ID 2
let promptingStrategies = $state<PromptingStrategy[]>([]);
let loading = $state(true);
let error = $state<string | null>(null);

export function getSelectedPromptingStrategy() {
    return selectedPromptingStrategy;
}

export function getPromptingStrategies() {
    return promptingStrategies;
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

export function setPromptingStrategies(newStrategies: PromptingStrategy[]) {
    promptingStrategies = newStrategies;
}

export function setSelectedPromptingStrategy(id: number | null) {
    selectedPromptingStrategy = id;
}

export interface CreatePromptingStrategyPayload {
    name: string;
    filename: string;
    description: string;
}

export async function createPromptingStrategy(strategy: CreatePromptingStrategyPayload) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/promptingstrategy/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(strategy),
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadPromptingStrategies(); // Reload the strategies list
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to create prompting strategy";
    }
}

export async function deletePromptingStrategy(id: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/promptingstrategy/${id}`, {
            method: "DELETE",
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadPromptingStrategies(); // Reload the strategies list
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to delete prompting strategy";
    }
}

export async function loadPromptingStrategies() {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/promptingstrategy/`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        promptingStrategies = await response.json();
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load prompting strategies";
        loading = false;
    }
}
