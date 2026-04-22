<script lang="ts">
    import GenerationMetadataTable from "./GenerationMetadataTable.svelte";
    import OutputResultTable from "./OutputResultTable.svelte";
    import Ratings from "./Ratings.svelte";
    import {
        getCurrentGeneration,
        getHighlightAllActive,
        setHighlightAllActive,
        getHideEmptyRowsActive,
        setHideEmptyRowsActive,
    } from "./stores/generationStore.svelte";

    let generationJson = $state("");
    let generation = $derived(getCurrentGeneration());
    let highlightAllActive = $derived(getHighlightAllActive());
    let hideEmptyRowsActive = $derived(getHideEmptyRowsActive());

    // Check if prompt_eval_count is a power of 2 or equals num_ctx (indicating potential pruning)
    let showPruningWarning = $derived.by(() => {
        if (!generation?.prompt_eval_count) return false;
        const count = generation.prompt_eval_count;

        // Check if it's a power of 2
        const isPowerOfTwo = count > 0 && (count & (count - 1)) === 0;

        // Check if it equals num_ctx from options
        let equalsNumCtx = false;
        if (generation.options) {
            try {
                const options =
                    typeof generation.options === "string"
                        ? JSON.parse(generation.options)
                        : generation.options;
                const numCtx = options.num_ctx;
                equalsNumCtx = numCtx && count === numCtx;
            } catch (e) {
                console.error("Failed to parse generation options:", e);
            }
        }

        return isPowerOfTwo || equalsNumCtx;
    });

    function toggleHighlightAll() {
        setHighlightAllActive(!highlightAllActive);
    }

    function toggleHideEmptyRows() {
        setHideEmptyRowsActive(!hideEmptyRowsActive);
    }

    $effect(() => {
        generationJson = generation ? JSON.stringify(generation, null, 2) : "";
    });
</script>

<h3 class="uk-card-title">Output</h3>

{#if showPruningWarning}
    <div class="uk-alert uk-alert-warning uk-margin-small-bottom">
        <p>
            <strong>Warning:</strong> The prompt_eval_count ({generation?.prompt_eval_count}) is a
            power of 2, which suggests the input prompt may have been pruned by Ollama.
        </p>
    </div>
{/if}

<textarea id="output-textarea" cols="100" rows="2" readonly value={generationJson}></textarea>
<div id="table-container" class="uk-overflow-auto"></div>

<h3>Result</h3>
<div class="uk-margin-small-bottom">
    <label class="uk-form-label">
        <input
            class="uk-checkbox"
            type="checkbox"
            checked={highlightAllActive}
            onchange={toggleHighlightAll}
        />
        Highlight all keys with colors
    </label>
    <label class="uk-form-label uk-margin-left">
        <input
            class="uk-checkbox"
            type="checkbox"
            checked={hideEmptyRowsActive}
            onchange={toggleHideEmptyRows}
        />
        Hide empty rows
    </label>
</div>
<OutputResultTable />

<h3 class="uk-margin-top">Ratings</h3>
<Ratings />

<div class="uk-margin-top">
    <GenerationMetadataTable collapsed={true} />
</div>
