<script lang="ts">
    import type { Field } from "../types/templateEditor.svelte";
    import { generateUid } from "../utils/uidUtils.svelte";

    let { field, index, removeField } = $props<{
        field: Field;
        index: number;
        removeField: (index: number) => void;
    }>();
</script>

<div class="uk-margin uk-card uk-card-default uk-card-body">
    <div class="uk-flex uk-flex-between uk-flex-middle uk-margin-bottom">
        <h4 class="uk-card-title uk-margin-remove">Field {index + 1}</h4>
        <button
            type="button"
            class="uk-button uk-button-danger uk-button-small"
            onclick={() => removeField(index)}
        >
            Remove
        </button>
    </div>

    <div class="uk-margin">
        <label class="uk-form-label">Field Name *</label>
        <div class="uk-form-controls">
            <input
                class="uk-input"
                type="text"
                bind:value={field.name}
                placeholder="Human-readable name"
                required
            />
        </div>
    </div>

    <div class="uk-margin">
        <label class="uk-form-label">Technical Key *</label>
        <div class="uk-form-controls">
            <input
                class="uk-input"
                type="text"
                bind:value={field.key}
                placeholder="snake_case_name"
                required
            />
        </div>
    </div>

    <div class="uk-margin">
        <label class="uk-form-label">Data Type *</label>
        <div class="uk-form-controls">
            <select class="uk-select" bind:value={field.type}>
                <option value="string">Text</option>
                <option value="int">Integer</option>
                <option value="float">Decimal</option>
                <option value="bool">True/False</option>
                <option value="list">String List</option>
                <option value="literal">Multiple Choice</option>
            </select>
        </div>
    </div>

    {#if ["int", "float"].includes(field.type)}
        <div class="uk-flex uk-child-width-1-2 uk-grid-small" uk-grid>
            <div>
                <label class="uk-form-label">Minimum</label>
                <div class="uk-form-controls">
                    <input class="uk-input" type="number" bind:value={field.min} />
                </div>
            </div>
            <div>
                <label class="uk-form-label">Maximum</label>
                <div class="uk-form-controls">
                    <input class="uk-input" type="number" bind:value={field.max} />
                </div>
            </div>
        </div>
    {/if}

    {#if field.type === "literal"}
        <div class="uk-margin">
            <label class="uk-form-label">Allowed Values (comma separated)</label>
            <div class="uk-form-controls">
                <input
                    class="uk-input"
                    type="text"
                    value={field.values?.join(", ") || ""}
                    oninput={(e) => {
                        field.values = (e.target as HTMLInputElement).value
                            .split(",")
                            .map((v) => v.trim())
                            .filter((v) => v);
                    }}
                    placeholder="Value 1, Value 2, Value 3"
                />
            </div>
        </div>
    {/if}
</div>
