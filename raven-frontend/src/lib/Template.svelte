<script lang="ts">
    import { onMount } from "svelte";
    import {
        getTemplateMode,
        getSelectedTemplate,
        getTemplates,
        getLoading,
        getError,
        getTemplateString,
        setTemplateMode,
        setSelectedTemplate,
        setTemplateString,
        loadTemplates,
    } from "./stores/templateStore.svelte";

    onMount(() => {
        loadTemplates();
    });

    $effect(() => {
        if (getTemplateMode() === "predefined" && getSelectedTemplate() !== null) {
            const selected = getTemplates().find((t) => t.id === getSelectedTemplate());
            if (selected) {
                setTemplateString(JSON.stringify(selected.schema_model_json, null, 2));
            }
        }
    });
</script>

<div class="uk-card uk-card-default uk-card-body">
    <h4 class="uk-card-title">Template</h4>

    <div class="uk-margin">
        <select
            class="uk-select uk-form-width-medium"
            value={getTemplateMode()}
            onchange={(e) => {
                const value = e.currentTarget.value;
                if (value === "predefined" || value === "custom") {
                    setTemplateMode(value);
                }
            }}
        >
            <option value="predefined">Predefined</option>
            <option value="custom">Custom</option>
        </select>
    </div>

    {#if getTemplateMode() === "predefined"}
        {#if getLoading()}
            <div class="uk-margin uk-text-center">
                <div uk-spinner="ratio: 1"></div>
                <p>Loading templates...</p>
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
                    data-testid="template-select"
                    value={getSelectedTemplate()}
                    onchange={(e) =>
                        setSelectedTemplate(e.target.value ? Number(e.target.value) : null)}
                >
                    <option value={null}>Select a template...</option>
                    {#each getTemplates() as template}
                        <option value={template.id}>{template.name}</option>
                    {/each}
                </select>
            </div>
        {/if}
    {:else}
        <textarea
            class="uk-textarea"
            rows="4"
            placeholder="Enter custom template here..."
            value={getTemplateString()}
            oninput={(e) => setTemplateString(e.currentTarget.value)}
        ></textarea>
    {/if}
</div>
