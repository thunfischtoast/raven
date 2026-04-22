<script lang="ts">
    import {
        getSelectedPromptingStrategy,
        setSelectedPromptingStrategy,
        getPromptingStrategies,
        getLoading,
        getError,
        loadPromptingStrategies,
    } from "./stores/promptingStrategyStore.svelte";
    import { onMount } from "svelte";

    onMount(() => {
        loadPromptingStrategies();
    });

    function handleStrategyChange(event: Event) {
        const target = event.target as HTMLSelectElement;
        const value = target.value;
        setSelectedPromptingStrategy(value === "" ? null : parseInt(value));
    }
</script>

<div class="uk-card uk-card-default uk-card-body">
    <h4 class="uk-card-title">Prompting Strategy</h4>

    {#if getLoading()}
        <div class="uk-margin uk-text-center">
            <div uk-spinner="ratio: 1"></div>
            <p>Loading strategies...</p>
        </div>
    {:else if getError()}
        <div class="uk-margin">
            <div class="uk-alert uk-alert-danger">
                <p>{getError()}</p>
            </div>
        </div>
    {:else}
        <div class="uk-margin">
            <select
                class="uk-select"
                data-testid="strategy-select"
                value={getSelectedPromptingStrategy() || ""}
                onchange={handleStrategyChange}
            >
                <option value="">Select a prompting strategy...</option>
                {#each getPromptingStrategies() as strategy}
                    <option value={strategy.id}
                        >{strategy.name} (ID: {strategy.id}, {strategy.filename})</option
                    >
                {/each}
            </select>
        </div>
    {/if}
</div>
