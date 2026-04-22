export interface Rating {
    id: number;
    generation_id: number;
    created_at: string;
    item_count: number;
    complete: boolean;
}

export interface RatingItem {
    id: number;
    value: string;
    accepted: boolean;
    comments: string;
    created_at: string;
    key: string;
    rating_id: number;
    revision: number;
    deny_reason: string;
    correct_answer: string;
    created_from: string;
    has_source: boolean;
    correct_source: string;
}

let ratings = $state<Rating[]>([]);
let ratingItems = $state<RatingItem[]>([]);
let loading = $state(false);
let ratingItemsLoading = $state(false);
let error = $state<string | null>(null);
let activeRatingId = $state<number | null>(null);
let isDenyPopupVisible = $state(false);

export function getDenyPopupVisible() {
    return isDenyPopupVisible;
}

export function setDenyPopupVisible(visible: boolean) {
    isDenyPopupVisible = visible;
}

export function getRatings() {
    return ratings;
}

export function getRatingsLoading() {
    return loading;
}

export function getRatingItemsLoading() {
    return ratingItemsLoading;
}

export function getRatingsError() {
    return error;
}

export function getRatingItems() {
    return ratingItems;
}

export function getRatingItemForKey(ratingId: number, key: string): RatingItem | undefined {
    return $state
        .snapshot(ratingItems)
        .find((item) => item.rating_id === ratingId && item.key === key);
}

export function getActiveRatingId() {
    return activeRatingId;
}

export async function setActiveRatingId(id: number | null) {
    activeRatingId = id;
    if (id !== null) {
        await loadRatingItemsForRating(id);
    }
}

import { API_BASE_URL } from "../config";
import { getUser } from "./userStore.svelte";

export async function loadRatingItemsForRating(ratingId: number) {
    ratingItemsLoading = true;
    error = null;

    try {
        const response = await fetch(`${API_BASE_URL}/ratings/${ratingId}/items`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        ratingItems = data;
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load rating items";
        console.error("Error loading rating items:", e);
        ratingItems = [];
    } finally {
        ratingItemsLoading = false;
    }
}

export async function createRating(generationId: number) {
    loading = true;
    error = null;

    try {
        const response = await fetch(`${API_BASE_URL}/ratings/${generationId}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
        });
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const newRating: Rating = await response.json();
        ratings = [...ratings, newRating];
        return newRating;
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to create rating";
        console.error("Error creating rating:", e);
        throw e;
    } finally {
        loading = false;
    }
}

export function updateRatingInStore(ratingId: number, updates: Partial<Rating>) {
    ratings = ratings.map((rating) =>
        rating.id === ratingId ? { ...rating, ...updates } : rating,
    );
}

export async function refreshRating(ratingId: number) {
    try {
        const response = await fetch(`${API_BASE_URL}/ratings/${ratingId}`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const updatedRating: Rating = await response.json();

        updateRatingInStore(ratingId, updatedRating);
    } catch (e) {
        console.error("Error refreshing rating:", e);
    }
}

export async function addRatingItemToStore(newItem: RatingItem) {
    ratingItems = [...ratingItems, newItem];

    // Refresh only the specific rating to get updated item count and completion status
    await refreshRating(newItem.rating_id);
}

export function clearRatings() {
    ratings = [];
    ratingItems = [];
    activeRatingId = null;
}

export async function loadRatingsForGeneration(generationId: number) {
    loading = true;
    error = null;
    clearRatings();

    try {
        const response = await fetch(`${API_BASE_URL}/ratings/generations/${generationId}/ratings`);
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        ratings = data["ratings"];

        // If there are ratings, select the one with the highest ID
        if (ratings.length > 0) {
            const mostRecentRating = ratings.reduce((prev, current) =>
                prev.id > current.id ? prev : current,
            );
            await setActiveRatingId(mostRecentRating.id);
        }
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to load ratings";
        console.error("Error loading ratings:", e);
        ratings = [];
    } finally {
        loading = false;
    }
}

export async function autoFillRatingItems(
    ratingId: number,
    dryRun: boolean = false,
): Promise<RatingItem[]> {
    loading = true;
    error = null;

    try {
        const currentUser = getUser();
        const userName = currentUser?.name || "anonymous";

        const response = await fetch(
            `${API_BASE_URL}/ratings/${ratingId}/auto-fill?user=${encodeURIComponent(userName)}&dry_run=${dryRun}`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
            },
        );
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        const addedItems: RatingItem[] = await response.json();

        if (!dryRun && addedItems.length > 0) {
            // Add the new items to the store
            ratingItems = [...ratingItems, ...addedItems];
            // Refresh the rating to update item count and completion status
            await refreshRating(ratingId);
        }

        return addedItems;
    } catch (e) {
        error = e instanceof Error ? e.message : "Failed to auto-fill rating items";
        console.error("Error auto-filling rating items:", e);
        throw e;
    } finally {
        loading = false;
    }
}
