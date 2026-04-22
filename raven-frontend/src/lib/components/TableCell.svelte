<script lang="ts">
    interface Props {
        value: any;
        existingRatingItem?: any;
        sourceValue?: any;
    }

    let { value, existingRatingItem = null, sourceValue = null }: Props = $props();

    // Extract the actual display value from the new structure
    let displayValue = $derived.by(() => {
        if (value && typeof value === "object" && value.value !== undefined) {
            return value.value;
        }
        return value;
    });

    // Extract the source from the new structure if not provided separately
    let displaySource = $derived.by(() => {
        if (sourceValue !== null) {
            return sourceValue;
        }
        if (value && typeof value === "object" && value.source !== undefined) {
            return value.source;
        }
        return null;
    });
</script>

<div style="margin-right: 8px; white-space: pre-line;">
    {#if existingRatingItem?.accepted === false}
        <span style="text-decoration: line-through; color: red;">{displayValue}</span>
        {#if existingRatingItem.correct_answer}
            <span style="color: green; margin-left: 8px;">{existingRatingItem.correct_answer}</span>
        {/if}
        {#if existingRatingItem.deny_reason}
            <span style="color: red; margin-left: 8px; font-style: italic;"
                >({existingRatingItem.deny_reason})</span
            >
        {/if}
    {:else}
        {displayValue}
    {/if}

    {#if displaySource || (existingRatingItem?.has_source && existingRatingItem?.accepted === false)}
        <div
            style="font-family: monospace; font-size: 0.85em; color: #666; margin-top: 4px; font-style: italic;"
        >
            {#if existingRatingItem?.has_source && existingRatingItem?.accepted === false}
                Source: <span style="text-decoration: line-through; color: red;"
                    >{displaySource}</span
                >
                {#if existingRatingItem.correct_source}
                    <div style="color: green; margin-top: 2px;">
                        Correct source: {existingRatingItem.correct_source}
                    </div>
                {/if}
            {:else}
                Source: {displaySource}
            {/if}
        </div>
    {/if}
</div>
