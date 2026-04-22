<script lang="ts">
    import { onMount } from "svelte";
    import {
        getBefundtexte,
        getLoading,
        getError,
        loadBefundtexte,
        deleteBefundtext,
        getCollections,
        loadCollections,
        createCollection,
        deleteCollection,
        addToCollection,
        removeFromCollection,
        getCurrentPage,
        getTotalPages,
        setCurrentPage,
        createReport,
    } from "./stores/reportStore.svelte";
    import { setActiveBefundtext } from "./stores/reportStore.svelte";

    let newCollectionName = $state("");
    let newCollectionIsPublic = $state(false);

    // Create report modal state
    let showCreateModal = $state(false);
    let newReportText = $state("");
    let newReportPatientId = $state("");
    let newReportDate = $state("");
    let newReportModality = $state("");
    let newReportNumberDay = $state(1);

    onMount(() => {
        loadBefundtexte();
        loadCollections();
    });

    function handleCreateCollection() {
        if (newCollectionName.trim()) {
            createCollection({
                name: newCollectionName,
                is_public: newCollectionIsPublic,
            });
            newCollectionName = "";
            newCollectionIsPublic = false;
        }
    }

    function handleDeleteCollection(id: number) {
        if (confirm("Möchten Sie diese Sammlung wirklich löschen?")) {
            deleteCollection(id);
        }
    }

    function handleAddToCollection(collectionId: number, reportId: number) {
        addToCollection(collectionId, reportId);
    }

    function handleRemoveFromCollection(collectionId: number, reportId: number) {
        removeFromCollection(collectionId, reportId);
    }

    function handleDelete(id: number) {
        if (confirm("Möchten Sie diesen Befundtext wirklich löschen?")) {
            deleteBefundtext(id);
        }
    }

    function handleSelect(id: number) {
        setActiveBefundtext(id);
    }

    const befundtexte = $derived(getBefundtexte());
    const collections = $derived(getCollections());
    const loading = $derived(getLoading());
    const error = $derived(getError());
    const currentPage = $derived(getCurrentPage());
    const totalPages = $derived(getTotalPages());

    function handlePageChange(page: number) {
        setCurrentPage(page);
    }

    function openCreateModal() {
        showCreateModal = true;
        // Reset form
        newReportText = "";
        newReportPatientId = "";
        newReportDate = "";
        newReportModality = "";
        newReportNumberDay = 1;

        // Use setTimeout to ensure DOM is updated before showing modal
        setTimeout(() => {
            const modal = document.getElementById("create-report-modal");
            if (modal && window.UIkit) {
                window.UIkit.modal(modal).show();
            }
        }, 0);
    }

    function closeCreateModal() {
        const modal = document.getElementById("create-report-modal");
        if (modal && window.UIkit) {
            window.UIkit.modal(modal).hide();
        }
        showCreateModal = false;
    }

    async function handleCreateReport() {
        if (!newReportText.trim()) {
            return;
        }

        try {
            await createReport({
                text: newReportText,
                patient_id: newReportPatientId || undefined,
                date: newReportDate || undefined,
                modality: newReportModality || undefined,
                report_number_day: newReportNumberDay,
            });
            closeCreateModal();
        } catch (e) {
            // Error is handled in the store
            console.error("Failed to create report:", e);
        }
    }
</script>

<div class="uk-section uk-section-default uk-padding-small">
    <div class="uk-container">
        <div class="uk-grid" uk-grid>
            <div class="uk-width-2-3">
                <h2 class="uk-heading-bullets">Reports</h2>
            </div>
            <div class="uk-width-1-3 uk-text-right">
                <button
                    class="uk-button uk-button-primary"
                    onclick={openCreateModal}
                    aria-label="Create new report"
                >
                    Create Report
                </button>
            </div>
        </div>

        {#if error}
            <div class="uk-alert-danger" uk-alert>
                <p>{error}</p>
            </div>
        {/if}

        {#if loading}
            <div class="uk-text-center">
                <div uk-spinner></div>
                <p>Loading reports...</p>
            </div>
        {:else}
            <div class="uk-overflow-auto">
                <table
                    class="uk-table uk-table-hover uk-table-middle uk-table-divider"
                    aria-label="List of reports"
                >
                    <thead>
                        <tr>
                            <th>ID</th>
                            <th>Patient ID</th>
                            <th>Date</th>
                            <th>Modality</th>
                            <th>Text</th>
                            <th>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {#each befundtexte as befundtext}
                            <tr>
                                <td>{befundtext.id}</td>
                                <td>{befundtext.patient_id || "N/A"}</td>
                                <td>{new Date(befundtext.date).toLocaleString()}</td>
                                <td>{befundtext.modality || "N/A"}</td>
                                <td>
                                    <div class="uk-text-truncate" style="max-width: 300px;">
                                        {befundtext.text}
                                    </div>
                                    {#if befundtext.collections?.length}
                                        <div class="uk-margin-small-top">
                                            {#each befundtext.collections as collection}
                                                <span class="uk-label uk-margin-small-right">
                                                    {collection.name}
                                                </span>
                                            {/each}
                                        </div>
                                    {/if}
                                </td>
                                <td>
                                    <div class="uk-button-group">
                                        <button
                                            class="uk-button uk-button-primary uk-button-small"
                                            onclick={() => handleSelect(befundtext.id)}
                                            aria-label="Select report"
                                            style="margin-right: 5px;"
                                        >
                                            Select
                                        </button>
                                        <button
                                            class="uk-button uk-button-danger uk-button-small"
                                            onclick={() => handleDelete(befundtext.id)}
                                            aria-label="Befundtext löschen"
                                            style="margin-right: 5px;"
                                        >
                                            Delete
                                        </button>
                                        <div class="uk-inline">
                                            <button
                                                class="uk-button uk-button-default uk-button-small"
                                                type="button"
                                                aria-label="Sammlung auswählen"
                                            >
                                                To collection...
                                            </button>
                                            <div uk-dropdown="mode: click">
                                                <ul class="uk-nav uk-dropdown-nav">
                                                    {#each collections as collection}
                                                        <li>
                                                            {#if befundtext.collections?.some((c) => c.id === collection.id)}
                                                                <a
                                                                    href="#"
                                                                    onclick={(e) => {
                                                                        e.preventDefault();
                                                                        handleRemoveFromCollection(
                                                                            collection.id,
                                                                            befundtext.id,
                                                                        );
                                                                    }}
                                                                >
                                                                    ✓ {collection.name}
                                                                </a>
                                                            {:else}
                                                                <a
                                                                    href="#"
                                                                    onclick={(e) => {
                                                                        e.preventDefault();
                                                                        handleAddToCollection(
                                                                            collection.id,
                                                                            befundtext.id,
                                                                        );
                                                                    }}
                                                                >
                                                                    {collection.name}
                                                                </a>
                                                            {/if}
                                                        </li>
                                                    {/each}
                                                </ul>
                                            </div>
                                        </div>
                                    </div>
                                </td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            </div>

            <nav aria-label="Pagination">
                <ul class="uk-pagination" uk-margin>
                    <li class:uk-disabled={currentPage === 1}>
                        <a
                            aria-label="Pagination back"
                            href="#"
                            onclick={(e) => {
                                e.preventDefault();
                                handlePageChange(currentPage - 1);
                            }}><span uk-pagination-previous></span></a
                        >
                    </li>
                    {#each Array(totalPages) as _, i}
                        <li class:uk-active={currentPage === i + 1}>
                            <a
                                href="#"
                                onclick={(e) => {
                                    e.preventDefault();
                                    handlePageChange(i + 1);
                                }}
                                >{i + 1}
                            </a>
                        </li>
                    {/each}
                    <li class:uk-disabled={currentPage === totalPages}>
                        <a
                            aria-label="Pagination Forward"
                            href="#"
                            onclick={(e) => {
                                e.preventDefault();
                                handlePageChange(currentPage + 1);
                            }}
                        >
                            <span uk-pagination-next></span>
                        </a>
                    </li>
                </ul>
            </nav>
        {/if}

        <div class="uk-width-1-3">
            <h2 class="uk-heading-bullet">Collections</h2>
            <div class="uk-margin">
                <div class="uk-grid-small" uk-grid>
                    <div class="uk-width-expand">
                        <input
                            class="uk-input"
                            type="text"
                            placeholder="New collection..."
                            data-testid="new-collection-name"
                            bind:value={newCollectionName}
                            aria-label="Enter name for new collection"
                        />
                    </div>
                    <div class="uk-width-auto">
                        <label class="uk-form-label">
                            <input
                                class="uk-checkbox"
                                type="checkbox"
                                bind:checked={newCollectionIsPublic}
                            />
                            Öffentlich
                        </label>
                    </div>
                    <div class="uk-width-auto">
                        <button
                            class="uk-button uk-button-primary"
                            data-testid="create-collection-btn"
                            onclick={handleCreateCollection}
                            aria-label="Create new collection"
                        >
                            Erstellen
                        </button>
                    </div>
                </div>
            </div>
            <table
                class="uk-table uk-table-small uk-table-hover uk-table-divider"
                aria-label="Collection list"
            >
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Status</th>
                        <th>Text count</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {#each collections as collection}
                        <tr>
                            <td>{collection.id}</td>
                            <td>{collection.name}</td>
                            <td>
                                {#if collection.is_public}
                                    <span class="uk-label uk-label-success">Public</span>
                                {:else}
                                    <span class="uk-label">Private</span>
                                {/if}
                            </td>
                            <td>{collection.reports?.length || 0}</td>
                            <td>
                                <button
                                    class="uk-button uk-button-danger uk-button-small"
                                    onclick={() => handleDeleteCollection(collection.id)}
                                    aria-label="Sammlung löschen"
                                >
                                    Löschen
                                </button>
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>
    </div>
</div>

<!-- Create Report Modal -->
{#if showCreateModal}
    <div id="create-report-modal" class="uk-modal" uk-modal>
        <div class="uk-modal-dialog">
            <button
                class="uk-modal-close-default"
                type="button"
                uk-close
                onclick={closeCreateModal}
                aria-label="Close modal"
            ></button>
            <div class="uk-modal-header">
                <h2 class="uk-modal-title">Create New Report</h2>
            </div>
            <div class="uk-modal-body">
                <form class="uk-form-stacked">
                    <div class="uk-margin">
                        <label class="uk-form-label" for="report-text">Report Text *</label>
                        <div class="uk-form-controls">
                            <textarea
                                id="report-text"
                                class="uk-textarea"
                                rows="6"
                                placeholder="Enter report text..."
                                bind:value={newReportText}
                                required
                            ></textarea>
                        </div>
                    </div>
                    <div class="uk-margin">
                        <label class="uk-form-label" for="patient-id">Patient ID</label>
                        <div class="uk-form-controls">
                            <input
                                id="patient-id"
                                class="uk-input"
                                type="text"
                                placeholder="Patient ID (optional)"
                                bind:value={newReportPatientId}
                            />
                        </div>
                    </div>
                    <div class="uk-margin">
                        <label class="uk-form-label" for="report-date">Date</label>
                        <div class="uk-form-controls">
                            <input
                                id="report-date"
                                class="uk-input"
                                type="datetime-local"
                                bind:value={newReportDate}
                            />
                        </div>
                    </div>
                    <div class="uk-margin">
                        <label class="uk-form-label" for="modality">Modality</label>
                        <div class="uk-form-controls">
                            <input
                                id="modality"
                                class="uk-input"
                                type="text"
                                placeholder="Modality (optional)"
                                bind:value={newReportModality}
                            />
                        </div>
                    </div>
                    <div class="uk-margin">
                        <label class="uk-form-label" for="report-number">Report Number (Day)</label>
                        <div class="uk-form-controls">
                            <input
                                id="report-number"
                                class="uk-input"
                                type="number"
                                min="1"
                                bind:value={newReportNumberDay}
                            />
                        </div>
                    </div>
                </form>
            </div>
            <div class="uk-modal-footer uk-text-right">
                <button
                    class="uk-button uk-button-default uk-margin-small-right"
                    type="button"
                    onclick={closeCreateModal}
                >
                    Cancel
                </button>
                <button
                    class="uk-button uk-button-primary"
                    type="button"
                    onclick={handleCreateReport}
                    disabled={!newReportText.trim() || loading}
                >
                    {loading ? "Creating..." : "Create Report"}
                </button>
            </div>
        </div>
    </div>
{/if}
