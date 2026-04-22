<script lang="ts">
    import TableRow from "./TableRow.svelte";

    let {
        responseData,
        generationId,
        activeRatingId,
        templateSchema = null,
        depth = 0,
        sourceData = null,
        keyPrefix = "",
    } = $props();
</script>

<table class="uk-table" style="border-collapse: collapse;">
    {#each Object.entries(responseData) as [key, valueObj]}
        {@const isNewFormat =
            valueObj &&
            typeof valueObj === "object" &&
            valueObj.value !== undefined &&
            valueObj.source !== undefined}
        {@const actualValue = isNewFormat ? valueObj.value : valueObj}

        <TableRow
            keyName={key}
            value={actualValue}
            {generationId}
            {activeRatingId}
            {templateSchema}
            {depth}
            sourceData={sourceData || responseData}
            {keyPrefix}
        />
    {/each}
</table>
