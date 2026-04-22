<script lang="ts">
    import { getCollections, saveBefundtext, loadCollections } from "../stores/reportStore.svelte";
    import { onMount } from "svelte";

    interface Props {
        isOpen: boolean;
        text: string;
        onClose: () => void;
        onSave: () => void;
    }

    let { isOpen, text, onClose, onSave }: Props = $props();

    let patient_id = $state("");
    let date = $state(new Date().toISOString().split("T")[0]); // Today's date
    let modality = $state("");
    let selectedCollectionId = $state<number | null>(null);
    let saving = $state(false);

    let collections = $derived(getCollections());

    onMount(() => {
        loadCollections();
    });

    async function handleSave() {
        if (!text.trim()) {
            alert("Text cannot be empty");
            return;
        }

        saving = true;
        try {
            const reportData = {
                text: text.trim(),
                patient_id: patient_id.trim() || undefined,
                date,
                modality: modality.trim() || undefined,
                collection_id: selectedCollectionId || undefined,
            };

            await saveBefundtext(reportData);
            onSave();
            handleClose();
        } catch (error) {
            console.error("Save error:", error);
            alert(error instanceof Error ? error.message : "Failed to save report");
        } finally {
            saving = false;
        }
    }

    function handleClose() {
        patient_id = "";
        date = new Date().toISOString().split("T")[0];
        modality = "";
        selectedCollectionId = null;
        onClose();
    }
</script>

{#if isOpen}
    <div class="uk-modal uk-open" style="display: block;">
        <div class="uk-modal-dialog">
            <button class="uk-modal-close-default" type="button" onclick={handleClose} uk-close
            ></button>

            <div class="uk-modal-header">
                <h2 class="uk-modal-title">Save Report</h2>
            </div>

            <div class="uk-modal-body">
                <form class="uk-form-stacked">
                    <div class="uk-margin">
                        <label class="uk-form-label" for="patient-id">Patient ID</label>
                        <div class="uk-form-controls">
                            <input
                                class="uk-input"
                                id="patient-id"
                                type="text"
                                placeholder="Enter patient ID (optional)"
                                bind:value={patient_id}
                            />
                        </div>
                    </div>

                    <div class="uk-margin">
                        <label class="uk-form-label" for="date">Date</label>
                        <div class="uk-form-controls">
                            <input
                                class="uk-input"
                                id="date"
                                type="date"
                                bind:value={date}
                                required
                            />
                        </div>
                    </div>

                    <div class="uk-margin">
                        <label class="uk-form-label" for="modality">Modality</label>
                        <div class="uk-form-controls">
                            <input
                                class="uk-input"
                                id="modality"
                                type="text"
                                placeholder="e.g., CT, MRI, X-Ray (optional)"
                                bind:value={modality}
                            />
                        </div>
                    </div>

                    <div class="uk-margin">
                        <label class="uk-form-label" for="collection">Collection</label>
                        <div class="uk-form-controls">
                            <select
                                class="uk-select"
                                id="collection"
                                bind:value={selectedCollectionId}
                            >
                                <option value={null}>No collection</option>
                                {#each collections as collection}
                                    <option value={collection.id}>{collection.name}</option>
                                {/each}
                            </select>
                        </div>
                    </div>

                    <div class="uk-margin">
                        <label class="uk-form-label">Text Preview</label>
                        <div class="uk-form-controls">
                            <textarea class="uk-textarea" rows="5" readonly value={text}></textarea>
                        </div>
                    </div>
                </form>
            </div>

            <div class="uk-modal-footer uk-text-right">
                <button
                    class="uk-button uk-button-default uk-margin-small-right"
                    type="button"
                    onclick={handleClose}
                    disabled={saving}
                >
                    Cancel
                </button>
                <button
                    class="uk-button uk-button-primary"
                    type="button"
                    onclick={handleSave}
                    disabled={saving || !text.trim()}
                >
                    {saving ? "Saving..." : "Save Report"}
                </button>
            </div>
        </div>
    </div>
{/if}
