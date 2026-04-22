<script lang="ts">
    import { getCurrentGeneration } from "./stores/generationStore.svelte";
    import {
        getActiveRatingId,
        getRatingItems,
        addRatingItemToStore,
    } from "./stores/ratingsStore.svelte";
    import { getTemplates } from "./stores/templateStore.svelte";
    import ResponseDataTable from "./components/ResponseDataTable.svelte";
    import { API_BASE_URL } from "./config";
    import { getUser } from "./stores/userStore.svelte";

    let generation = $derived(getCurrentGeneration());
    let activeRatingId = $derived(getActiveRatingId());
    let templates = $derived(getTemplates());
    let ratingItems = $derived(getRatingItems());
    let currentUser = $derived(getUser());

    let templateSchema = $derived.by(() => {
        if (!generation?.template_id) return null;
        const template = templates.find((t) => t.id === generation.template_id);
        return template?.schema_model_json || null;
    });

    let responseData = $derived.by(() => {
        if (!generation) {
            return null;
        }
        try {
            const parsed =
                typeof generation.result_parsed === "string"
                    ? JSON.parse(generation.result_parsed)
                    : generation.result_parsed;
            return parsed;
        } catch (e) {
            console.error("[OutputResultTable] Failed to parse response:", e);
            return null;
        }
    });

    // Get all unrated items (items that don't have a rating item yet)
    let unratedItems = $derived.by(() => {
        if (!responseData || !activeRatingId) return [];

        const allKeys = getAllKeys(responseData);
        const ratedKeys = new Set(
            ratingItems.filter((item) => item.rating_id === activeRatingId).map((item) => item.key),
        );

        return allKeys.filter(({ key }) => !ratedKeys.has(key));
    });

    // Recursively get all key-value pairs from nested objects
    function getAllKeys(obj: any, prefix = ""): Array<{ key: string; value: any }> {
        const result: Array<{ key: string; value: any }> = [];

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
                    result.push({ key: fullKey, value: valueObj.value });
                }
            } else if (valueObj && typeof valueObj === "object" && !Array.isArray(valueObj)) {
                // This is a nested object, recurse
                result.push(...getAllKeys(valueObj, fullKey));
            } else {
                result.push({ key: fullKey, value: valueObj });
            }
        }

        return result;
    }

    let acceptingAll = $state(false);

    async function acceptAllUnrated() {
        if (!activeRatingId || unratedItems.length === 0) return;

        acceptingAll = true;

        try {
            for (const { key, value } of unratedItems) {
                // Check if this field has a corresponding source field
                const hasSourceField =
                    templateSchema?.properties &&
                    templateSchema.properties.hasOwnProperty(`${key}__source`);

                // Get the source value from the new structure
                let sourceValue = null;
                if (
                    responseData[key] &&
                    typeof responseData[key] === "object" &&
                    responseData[key].source !== undefined
                ) {
                    sourceValue = responseData[key].source;
                }

                const response = await fetch(`${API_BASE_URL}/ratings/${activeRatingId}/items`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                    },
                    body: JSON.stringify({
                        key,
                        value: String(value),
                        user: currentUser?.name || "anonymous",
                        accepted: true,
                        deny_reason: "",
                        comments: "",
                        correct_answer: "",
                        created_from: "bulk_accept",
                        has_source: hasSourceField || false,
                        correct_source: null,
                        source: sourceValue,
                    }),
                });

                if (response.ok) {
                    const newRatingItem = await response.json();
                    await addRatingItemToStore(newRatingItem);
                } else {
                    console.error(`Failed to accept item ${key}:`, await response.text());
                }
            }
        } catch (error) {
            console.error("Error accepting all unrated items:", error);
        } finally {
            acceptingAll = false;
        }
    }
</script>

{#if responseData}
    <div style="max-height: 60vh; overflow-y: auto;">
        <ResponseDataTable
            {responseData}
            generationId={generation?.id ?? 0}
            {activeRatingId}
            {templateSchema}
            depth={0}
            sourceData={responseData}
        />
    </div>

    {#if activeRatingId && unratedItems.length > 0}
        <div class="uk-margin-top">
            <button
                class="uk-button uk-button-primary"
                onclick={acceptAllUnrated}
                disabled={acceptingAll}
            >
                {#if acceptingAll}
                    <div uk-spinner="ratio: 0.5"></div>
                    Accepting all ({unratedItems.length}) items...
                {:else}
                    Accept all unrated items ({unratedItems.length})
                {/if}
            </button>
        </div>
    {/if}
{:else if generation}
    <div class="uk-alert uk-alert-warning">
        <p>Unable to parse response data</p>
    </div>
{:else}
    <p>No data</p>
{/if}
