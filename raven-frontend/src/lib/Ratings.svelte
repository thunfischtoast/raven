<script lang="ts">
    import {
        getRatings,
        getRatingsLoading,
        getRatingsError,
        createRating,
        getActiveRatingId,
        setActiveRatingId,
        autoFillRatingItems,
        type Rating,
    } from "./stores/ratingsStore.svelte";
    import { getCurrentGeneration } from "./stores/generationStore.svelte";
    import { getUser } from "./stores/userStore.svelte";

    let currentGeneration = $derived(getCurrentGeneration());
    let ratings = $derived(getRatings());
    let ratingsLoading = $derived(getRatingsLoading());
    let ratingsError = $derived(getRatingsError());
    let activeRatingId = $derived(getActiveRatingId());

    function handleRatingClick(ratingId: number) {
        // Check if user is set
        if (!getUser()) {
            // Trigger the user modal by dispatching a custom event
            const event = new CustomEvent("openUserModal");
            document.dispatchEvent(event);
            return;
        }

        // Set the active rating if user is set
        setActiveRatingId(ratingId);
    }

    async function handleCreateRating() {
        const generation = getCurrentGeneration();
        if (!generation) {
            console.error("No generation selected");
            return;
        }
        try {
            const newRating: Rating = await createRating(generation.id);
            handleRatingClick(newRating.id);
        } catch (e) {
            console.error("Failed to create rating:", e);
        }
    }

    async function handleAutoFill() {
        if (!activeRatingId) {
            console.error("No rating selected");
            return;
        }
        try {
            await autoFillRatingItems(activeRatingId);
        } catch (e) {
            console.error("Failed to auto-fill rating items:", e);
        }
    }
</script>

<div id="ratings-list-2" class="uk-margin">
    {#if !currentGeneration}
        <p class="uk-text-muted">Select a generation to view ratings</p>
    {:else if ratingsLoading}
        <div uk-spinner></div>
    {:else if ratingsError}
        <div class="uk-alert uk-alert-danger">
            <p>{ratingsError}</p>
        </div>
    {:else if ratings.length === 0}
        <p>No ratings yet for this generation</p>
    {:else}
        <table class="uk-table uk-table-small uk-table-hover uk-table-divider">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Created</th>
                    <th>Items</th>
                    <th>Status</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody>
                {#each ratings as rating}
                    <tr
                        class:uk-active={rating.id === activeRatingId}
                        style="cursor: pointer;"
                        onclick={() => handleRatingClick(rating.id)}
                    >
                        <td>{rating.id}</td>
                        <td>{new Date(rating.created_at).toLocaleString("de-DE")}</td>
                        <td>{rating.item_count}</td>
                        <td>
                            {#if rating.complete}
                                Complete ✅
                            {:else}
                                Open ⚪
                            {/if}
                        </td>
                    </tr>
                {/each}
            </tbody>
        </table>
    {/if}
</div>

<div class="uk-margin">
    <button
        class="uk-button uk-button-primary"
        data-testid="create-rating-btn"
        onclick={handleCreateRating}
        disabled={!currentGeneration}
    >
        Create Rating
    </button>
    <button
        class="uk-button uk-button-secondary uk-margin-small-left"
        data-testid="autofill-rating-btn"
        onclick={handleAutoFill}
        disabled={!activeRatingId || ratingsLoading}
    >
        Auto-Fill Rating
    </button>
</div>
