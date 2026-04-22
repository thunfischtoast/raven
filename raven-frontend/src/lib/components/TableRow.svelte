<script lang="ts">
    import TableCell from "./TableCell.svelte";
    import ResponseDataTable from "./ResponseDataTable.svelte";
    import RatingItem from "../RatingItem.svelte";
    import { getRatingItemForKey, getRatingItemsLoading } from "../stores/ratingsStore.svelte";
    import {
        setHoveredValue,
        getHighlightAllActive,
        getKeyColorMap,
        getCurrentGeneration,
        getHideEmptyRowsActive,
    } from "../stores/generationStore.svelte";

    let {
        keyName,
        value,
        generationId,
        activeRatingId,
        templateSchema = null,
        depth = 0,
        sourceData = null,
        keyPrefix = "",
    } = $props();

    let loading = $derived(getRatingItemsLoading());
    let existingRatingItem = $derived(
        !loading && activeRatingId ? getRatingItemForKey(activeRatingId, keyName) : undefined,
    );
    let highlightAllActive = $derived(getHighlightAllActive());
    let hideEmptyRowsActive = $derived(getHideEmptyRowsActive());
    let keyColorMap = $derived(getKeyColorMap());

    // Build the full key path for nested objects
    let fullKeyPath = $derived.by(() => {
        return keyPrefix ? `${keyPrefix}.${keyName}` : keyName;
    });

    // Get the color for this key when highlight all is active
    let keyColor = $derived.by(() => {
        if (!highlightAllActive) return null;
        return keyColorMap.get(fullKeyPath) || null;
    });

    // Get source data for this field
    let sourceValue = $derived.by(() => {
        if (!sourceData) return null;

        // Check if this is the new structure with value/source objects
        if (
            sourceData[keyName] &&
            typeof sourceData[keyName] === "object" &&
            sourceData[keyName].source !== undefined
        ) {
            return sourceData[keyName].source;
        }

        // Fallback to old structure (for backward compatibility)
        const sourceKey = `${keyName}__source`;
        return sourceData[sourceKey] || null;
    });

    // Check if the key has an occurrence in the input text
    let hasOccurrenceInText = $derived.by(() => {
        if (!highlightAllActive) return false;

        // Get the current generation's input text
        const generation = getCurrentGeneration();
        if (!generation?.input_text) return false;

        const inputTextLower = generation.input_text.toLowerCase();

        // First check if we have a source value
        if (sourceValue) {
            // Split source value by dots to handle multiple sentences
            const sentences = sourceValue
                .split(".")
                .map((s) => s.trim())
                .filter((s) => s.length > 0);

            // Check if any sentence appears in the input text (case insensitive)
            return sentences.some((sentence) => inputTextLower.includes(sentence.toLowerCase()));
        }

        // If no source value, check if the field value itself is a string and appears in the text
        let actualValue = value;

        // If value is the new structure, extract the actual value
        if (value && typeof value === "object" && value.value !== undefined) {
            actualValue = value.value;
        }

        if (typeof actualValue === "string" && actualValue.trim().length > 0) {
            // Split field value by dots to handle multiple sentences
            const sentences = actualValue
                .split(".")
                .map((s) => s.trim())
                .filter((s) => s.length > 0);

            // Check if any sentence appears in the input text (case insensitive)
            return sentences.some((sentence) => inputTextLower.includes(sentence.toLowerCase()));
        }

        return false;
    });

    // Extract title from template schema
    let displayName = $derived.by(() => {
        if (!templateSchema?.properties?.[keyName]) {
            return keyName;
        }

        const property = templateSchema.properties[keyName];

        // Check for direct title
        if (property.title) {
            return property.title;
        }

        // Check for title in anyOf array (for literal types)
        if (property.anyOf && Array.isArray(property.anyOf)) {
            for (const option of property.anyOf) {
                if (option.title) {
                    return option.title;
                }
            }
        }

        return keyName;
    });

    // Dynamic styles for the row
    let rowStyle = $derived.by(() => {
        if (keyColor && hasOccurrenceInText) {
            return `background-color: ${keyColor};`;
        }
        return "";
    });

    // Dynamic styles for the key name when highlighted
    let keyStyle = $derived.by(() => {
        if (keyColor && hasOccurrenceInText) {
            // Use a slightly darker version of the background color for text
            const rgb = hexToRgb(keyColor);
            if (rgb) {
                const darkerColor = `rgb(${Math.max(0, rgb.r - 40)}, ${Math.max(0, rgb.g - 40)}, ${Math.max(0, rgb.b - 40)})`;
                return `color: ${darkerColor}; font-weight: bold;`;
            }
        }
        return "";
    });

    function hexToRgb(hex: string) {
        const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
        return result
            ? {
                  r: parseInt(result[1], 16),
                  g: parseInt(result[2], 16),
                  b: parseInt(result[3], 16),
              }
            : null;
    }

    // Check if this row should be hidden when hideEmptyRows is active
    let shouldHideRow = $derived.by(() => {
        if (!hideEmptyRowsActive) return false;

        // Don't hide if it's a nested object
        if (value && typeof value === "object") return false;

        // Check if value is empty (null, undefined, empty string, or whitespace only)
        const hasValue =
            value !== null &&
            value !== undefined &&
            (typeof value !== "string" || value.trim() !== "");

        // Check if there's a source value
        const hasSource =
            sourceValue !== null &&
            sourceValue !== undefined &&
            (typeof sourceValue !== "string" || sourceValue.trim() !== "");

        // Hide if neither value nor source exists
        return !hasValue && !hasSource;
    });
</script>

{#if !shouldHideRow}
    <tr
        data-generation-id={generationId}
        data-testid="result-row"
        style={rowStyle}
        onmouseenter={() => setHoveredValue(keyName)}
        onmouseleave={() => setHoveredValue(null)}
    >
        <th
            style="border: 1px solid black; padding: 8px; text-align: left; color: #666; {keyStyle}"
        >
            {displayName}
            <div
                style="font-family: monospace; font-size: 0.85em; color: #ccc; margin-top: 1px; font-style: italic; {keyStyle}"
            >
                {keyName}
            </div>
        </th>
        <td
            style="border: 1px solid black; padding: 4px;"
            class={`value-cell ${value && typeof value === "object" ? "nested-table-cell" : ""}`}
        >
            {#if value && typeof value === "object"}
                <ResponseDataTable
                    responseData={value}
                    {generationId}
                    {activeRatingId}
                    {templateSchema}
                    depth={depth + 1}
                    keyPrefix={fullKeyPath}
                />
            {:else}
                <div class="uk-flex uk-flex-middle uk-flex-between">
                    <TableCell {value} {existingRatingItem} {sourceValue} />
                    {#if activeRatingId !== null}
                        <div>
                            {#if loading}
                                <div uk-spinner></div>
                            {:else}
                                <RatingItem
                                    key={keyName}
                                    {value}
                                    ratingId={activeRatingId}
                                    accepted={existingRatingItem?.accepted ?? null}
                                    {templateSchema}
                                />
                            {/if}
                        </div>
                    {/if}
                </div>
            {/if}
        </td>
    </tr>
{/if}
