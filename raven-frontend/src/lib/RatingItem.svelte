<script lang="ts">
    import RatingItemDenyPopup from "./RatingItemDenyPopup.svelte";
    import { addRatingItemToStore } from "./stores/ratingsStore.svelte";
    import { getUser } from "./stores/userStore.svelte";
    import { getCurrentGeneration } from "./stores/generationStore.svelte";

    interface Props {
        key: string;
        value: string;
        ratingId: number;
        accepted: boolean | null;
        templateSchema?: any;
    }
    let { key, value, ratingId, accepted, templateSchema = null }: Props = $props();

    let showDenyPopup = $state(false);
    let currentUser = $derived(getUser());

    function handleDenyClick() {
        showDenyPopup = true;
    }

    function handleChangeClick() {
        accepted = null;
    }

    import { API_BASE_URL } from "./config";

    async function addRatingItem(
        isAccepted: boolean,
        deny_reason: string = "",
        comments: string = "",
        correct_answer: string = "",
        correct_source: string = "",
    ) {
        try {
            // Check if the field has a corresponding source field
            const hasSourceField =
                templateSchema?.properties &&
                templateSchema.properties.hasOwnProperty(`${key}__source`);

            // Get the source value from the current generation's result_parsed
            let sourceValue = null;
            const currentGeneration = getCurrentGeneration();
            if (currentGeneration?.result_parsed) {
                try {
                    const responseData =
                        typeof currentGeneration.result_parsed === "string"
                            ? JSON.parse(currentGeneration.result_parsed)
                            : currentGeneration.result_parsed;

                    if (
                        responseData[key] &&
                        typeof responseData[key] === "object" &&
                        responseData[key].source !== undefined
                    ) {
                        sourceValue = responseData[key].source;
                    }
                } catch (e) {
                    console.error("Error parsing response data for source:", e);
                }
            }

            const response = await fetch(`${API_BASE_URL}/ratings/${ratingId}/items`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    key,
                    value,
                    user: currentUser?.name || "anonymous",
                    accepted: isAccepted,
                    deny_reason: deny_reason,
                    comments: comments,
                    correct_answer: correct_answer,
                    created_from: "manual",
                    has_source: hasSourceField || false,
                    correct_source: hasSourceField && correct_source ? correct_source : null,
                    source: sourceValue,
                }),
            });

            if (response.ok) {
                const newRatingItem = await response.json();
                await addRatingItemToStore(newRatingItem);
                accepted = isAccepted;
            } else {
                console.error("Failed to update rating:", await response.text());
            }
        } catch (error) {
            console.error("Error updating rating:", error);
        }
    }
</script>

{#if accepted === null}
    {#if showDenyPopup}
        <RatingItemDenyPopup
            {key}
            {value}
            {ratingId}
            bind:showDenyPopup
            {addRatingItem}
            {templateSchema}
        />
    {:else}
        <div class="rate-button-list">
            <button
                class="accept"
                title="Accept"
                onclick={() => addRatingItem(true)}
                style="color: green;">✓</button
            >
            <button class="reject" title="Reject" onclick={handleDenyClick} style="color: red;"
                >✗</button
            >
        </div>
    {/if}
{:else}
    <span
        class="status {accepted ? 'accepted' : 'rejected'}"
        style="color: {accepted ? 'green' : 'red'}">{accepted ? "✓" : "✗"}</span
    >
    <button class="change-button" onclick={handleChangeClick}>⟲</button>
{/if}
