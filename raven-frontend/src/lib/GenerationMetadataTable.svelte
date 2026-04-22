<script lang="ts">
    import { getCurrentGeneration } from "./stores/generationStore.svelte";

    let generation = $derived(getCurrentGeneration());

    interface Props {
        collapsed?: boolean;
    }

    let { collapsed = false }: Props = $props();
    let isCollapsed = $state(collapsed);
</script>

<div>
    <button
        class="uk-button uk-button-link uk-text-left uk-padding-remove-left"
        onclick={() => (isCollapsed = !isCollapsed)}
        uk-icon={isCollapsed ? "chevron-right" : "chevron-down"}
    >
        Generation Metadata
    </button>

    {#if !isCollapsed}
        <table class="uk-table uk-table-small uk-table-hover uk-table-divider">
            <tbody>
                <tr><td><strong>ID</strong></td><td>{generation?.id || ""}</td></tr>
                <tr><td><strong>Provider</strong></td><td>{generation?.provider || ""}</td></tr>
                <tr><td><strong>Model</strong></td><td>{generation?.model || ""}</td></tr>
                <tr><td><strong>Created At</strong></td><td>{generation?.created_at || ""}</td></tr>
                <tr
                    ><td><strong>Total Duration</strong></td><td
                        >{generation?.total_duration || ""} ns</td
                    ></tr
                >
                <tr
                    ><td><strong>Load Duration</strong></td><td
                        >{generation?.load_duration || ""} ns</td
                    ></tr
                >
                <tr
                    ><td><strong>Prompt Eval Duration</strong></td><td
                        >{generation?.prompt_eval_duration || ""} ns</td
                    ></tr
                >
                <tr
                    ><td><strong>Eval Duration</strong></td><td
                        >{generation?.eval_duration || ""} ns</td
                    ></tr
                >
                <tr
                    ><td><strong>Prompt Eval Count</strong></td><td
                        >{generation?.prompt_eval_count || ""}</td
                    ></tr
                >
                <tr><td><strong>Eval Count</strong></td><td>{generation?.eval_count || ""}</td></tr>
                <tr
                    ><td><strong>Validation Success</strong></td><td
                        >{generation?.validation_success?.toString() || ""}</td
                    ></tr
                >
                <tr
                    ><td><strong>Template ID</strong></td><td>{generation?.template_id || ""}</td
                    ></tr
                >
                <tr><td><strong>Report ID</strong></td><td>{generation?.report_id || ""}</td></tr>
            </tbody>
        </table>
    {/if}
</div>
