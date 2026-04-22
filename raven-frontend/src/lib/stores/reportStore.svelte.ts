import type { ReportText, ReportTextCollection } from "../types/reports";

export const CUSTOM_BEFUNDTEXT_ID = -1;

let activeBefundtextId = $state<number | null>(null);
let befundtext = $state("");
let befundtexte = $state<ReportText[]>([]);
let collections = $state<ReportTextCollection[]>([]);
let loading = $state(false);
let error = $state<string | null>(null);
let currentPage = $state(1);
const pageSize = $state(10);
let totalItems = $state(0);

export function getCurrentPage() {
    return currentPage;
}

export function getPageSize() {
    return pageSize;
}

export function getTotalItems() {
    return totalItems;
}

export function getTotalPages() {
    return Math.ceil(totalItems / pageSize);
}

export function setCurrentPage(page: number) {
    currentPage = page;
    loadBefundtexte();
}

export function getActiveBefundtextId() {
    return activeBefundtextId;
}

export function setBefundtext(text: string) {
    befundtext = text;
    activeBefundtextId = CUSTOM_BEFUNDTEXT_ID;
}

export function setActiveBefundtext(id: number) {
    const report = befundtexte.find((b) => b.id === id);
    if (report) {
        activeBefundtextId = id;
        befundtext = report.text;
    } else {
        loadBefundtextById(id);
    }
}

export function setActiveBefundtextId(id: number | null) {
    activeBefundtextId = id;
}

import { API_BASE_URL } from "../config";

export async function loadBefundtextById(id: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/${id}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const report = await response.json();
        activeBefundtextId = id;
        befundtext = report.text;
    } catch (e) {
        console.error("Error loading Befundtext with id " + id, e);
        // Reset to custom mode if report not found
        activeBefundtextId = CUSTOM_BEFUNDTEXT_ID;
        befundtext = "";
        error = e instanceof Error ? e.message : "Fehler beim Laden des Befundtextes";
    } finally {
        loading = false;
    }
}

export function getBefundtext() {
    return befundtext;
}

export function getBefundtexte() {
    return befundtexte;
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

export function getCollections() {
    return collections;
}

export async function loadCollections() {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/collections/?offset=0&limit=100`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        collections = await response.json();
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Laden der Sammlungen";
        loading = false;
    }
}

export async function createCollection(collection: { name: string; is_public?: boolean }) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/collections/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(collection),
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadCollections(); // Reload the collections list
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Erstellen der Sammlung";
        loading = false;
    }
}

export async function deleteCollection(id: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/collections/${id}`, {
            method: "DELETE",
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadCollections(); // Reload the collections list
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Löschen der Sammlung";
        loading = false;
    }
}

export async function addToCollection(collectionId: number, reportId: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(
            `${API_BASE_URL}/reports/collections/${collectionId}/reports/${reportId}`,
            {
                method: "POST",
            },
        );
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadBefundtexte(); // Reload to get updated collection memberships
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Hinzufügen zur Sammlung";
        loading = false;
    }
}

export async function removeFromCollection(collectionId: number, reportId: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(
            `${API_BASE_URL}/reports/collections/${collectionId}/reports/${reportId}`,
            {
                method: "DELETE",
            },
        );
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadBefundtexte(); // Reload to get updated collection memberships
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Entfernen aus der Sammlung";
        loading = false;
    }
}

export async function loadBefundtexte() {
    loading = true;
    error = null;
    try {
        const offset = (currentPage - 1) * pageSize;
        const response = await fetch(`${API_BASE_URL}/reports?offset=${offset}&limit=${pageSize}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        befundtexte = data.items;
        totalItems = data.total;
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Laden der Befundtexte";
        loading = false;
    }
}

export async function deleteBefundtext(id: number) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/${id}`, {
            method: "DELETE",
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        await loadBefundtexte(); // Reload the list
        loading = false;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Löschen des Befundtextes";
        loading = false;
    }
}

export async function saveBefundtext(reportData: {
    text: string;
    patient_id?: string;
    date: string;
    modality?: string;
    collection_id?: number;
}) {
    loading = true;
    error = null;
    try {
        const response = await fetch(`${API_BASE_URL}/reports/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(reportData),
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const savedReport = await response.json();
        await loadBefundtexte(); // Reload the list
        loading = false;
        return savedReport;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Speichern des Befundtextes";
        loading = false;
        throw e;
    }
}

export async function createReport(reportData: {
    text: string;
    patient_id?: string;
    date?: string;
    modality?: string;
    report_number_day?: number;
}) {
    loading = true;
    error = null;
    try {
        // Format the data to match the backend model
        const formattedData = {
            text: reportData.text,
            patient_id: reportData.patient_id || null,
            date: reportData.date || new Date().toISOString(),
            modality: reportData.modality || null,
            report_number_day: reportData.report_number_day || 1,
        };

        const response = await fetch(`${API_BASE_URL}/reports/`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(formattedData),
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const savedReport = await response.json();
        await loadBefundtexte(); // Reload the list
        loading = false;
        return savedReport;
    } catch (e) {
        error = e instanceof Error ? e.message : "Fehler beim Erstellen des Reports";
        loading = false;
        throw e;
    }
}
