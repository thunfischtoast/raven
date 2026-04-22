export interface PaginationState {
    currentPage: number;
    totalItems: number;
    itemsPerPage: number;
}

let pagination = $state<PaginationState>({
    currentPage: 1,
    totalItems: 0,
    itemsPerPage: 50,
});

export function getPagination() {
    return pagination;
}

export function setPagination(newState: Partial<PaginationState>) {
    pagination = { ...pagination, ...newState };
}

export interface GenerationFilters {
    provider?: string;
    model?: string;
    template_id?: number;
    prompting_strategy_id?: number;
    report_id?: number;
    created_after?: string;
    created_before?: string;
    only_incomplete: boolean;
    sort_by?: string;
    sort_order: string;
}

export interface GenerationMetadata {
    id: number;
    provider: string;
    model: string;
    report_id: number;
    template_id: number;
    prompting_strategy_id: number;
    created_at: string;
    has_complete_ratings: boolean;
}

let generations = $state<GenerationMetadata[]>([]);
let loading = $state(false);
let error = $state<string | null>(null);
let filters = $state<GenerationFilters>({
    only_incomplete: false,
    sort_order: "desc",
});

export function getGenerations() {
    return generations;
}

export function getFilters() {
    return filters;
}

export function setFilters(newFilters: Partial<GenerationFilters>) {
    filters = { ...filters, ...newFilters };
}

export function setSortBy(field: string) {
    if (filters.sort_by === field) {
        // Cycle through sort orders: desc -> asc -> natural -> desc
        if (filters.sort_order === "desc") {
            filters.sort_order = "asc";
        } else if (filters.sort_order === "asc") {
            filters.sort_order = "natural";
            filters.sort_by = undefined;
        } else {
            filters.sort_order = "desc";
            filters.sort_by = field;
        }
    } else {
        // New field, start with descending
        filters.sort_by = field;
        filters.sort_order = "desc";
    }
}

export function getSortIndicator(field: string): string {
    if (filters.sort_by === field) {
        return filters.sort_order === "asc" ? " ↑" : " ↓";
    }
    return "";
}

export function clearFilters() {
    filters = {
        only_incomplete: false,
        sort_order: "desc",
    };
}

export function getGenerationsLoading() {
    return loading;
}

export function getGenerationsError() {
    return error;
}

import { API_BASE_URL } from "../config";

export async function loadGenerations(page: number = 1, limit: number = 50) {
    loading = true;
    error = null;

    try {
        const offset = (page - 1) * limit;
        const params = new URLSearchParams({
            offset: offset.toString(),
            limit: limit.toString(),
        });

        // Add filter parameters
        if (filters.provider) params.append("provider", filters.provider);
        if (filters.model) params.append("model", filters.model);
        if (filters.template_id) params.append("template_id", filters.template_id.toString());
        if (filters.prompting_strategy_id)
            params.append("prompting_strategy_id", filters.prompting_strategy_id.toString());
        if (filters.report_id) params.append("report_id", filters.report_id.toString());
        if (filters.created_after) params.append("created_after", filters.created_after);
        if (filters.created_before) params.append("created_before", filters.created_before);
        params.append("only_incomplete", filters.only_incomplete.toString());

        // Add sorting parameters
        if (filters.sort_by) params.append("sort_by", filters.sort_by);
        params.append("sort_order", filters.sort_order);

        const response = await fetch(`${API_BASE_URL}/generations/?${params}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        generations = data["generations"];
        setPagination({
            currentPage: page,
            totalItems: data["total"] || generations.length,
            itemsPerPage: limit,
        });
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load generations";
        console.error("Error loading generations:", e);
    } finally {
        loading = false;
    }
}
