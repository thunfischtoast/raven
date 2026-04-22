<script lang="ts">
    import { onMount } from "svelte";
    import {
        loadGenerations,
        getGenerations,
        getGenerationsLoading,
        getGenerationsError,
        getPagination,
        getFilters,
        setFilters,
        clearFilters,
        setSortBy,
        getSortIndicator,
    } from "./stores/generationListStore.svelte";
    import { loadGeneration, getCurrentGeneration } from "./stores/generationStore.svelte";
    import { getTemplates } from "./stores/templateStore.svelte";

    async function handleReload() {
        const { currentPage, itemsPerPage } = getPagination();
        await loadGenerations(currentPage, itemsPerPage);
    }

    async function handlePageChange(page: number) {
        const { itemsPerPage } = getPagination();
        await loadGenerations(page, itemsPerPage);
    }

    async function handleFilterChange() {
        await loadGenerations(1); // Reset to first page when filtering
    }

    async function handleClearFilters() {
        clearFilters();
        await loadGenerations(1);
    }

    async function handleSort(field: string) {
        setSortBy(field);
        await loadGenerations(1); // Reset to first page when sorting
    }

    let generations = $derived(getGenerations());
    let loading = $derived(getGenerationsLoading());
    let error = $derived(getGenerationsError());
    let currentGeneration = $derived(getCurrentGeneration());
    let filters = getFilters();
    let showFilters = $state(false);

    onMount(() => {
        handleReload();
    });
</script>

<div class="uk-margin">
    <div class="uk-flex uk-flex-middle uk-margin-small-bottom">
        <h3 class="uk-margin-remove">Recent Generations</h3>
        <button
            class="uk-button uk-button-default uk-button-small uk-margin-small-left"
            uk-icon="refresh"
            onclick={handleReload}
            title="Reload generations"
            disabled={loading}
        >
            {#if loading}
                <span uk-spinner="ratio: 0.6"></span>
            {/if}
            Reload
        </button>
        <button
            class="uk-button uk-button-default uk-button-small uk-margin-small-left"
            uk-icon="settings"
            onclick={() => (showFilters = !showFilters)}
            title="Toggle filters"
        >
            Filters
        </button>
    </div>

    {#if showFilters}
        <div class="uk-card uk-card-default uk-card-body uk-margin-small">
            <div class="uk-grid-small uk-child-width-1-3@m uk-child-width-1-2@s" uk-grid>
                <div>
                    <label class="uk-form-label">Provider</label>
                    <select
                        class="uk-select"
                        bind:value={filters.provider}
                        onchange={handleFilterChange}
                    >
                        <option value="">All providers</option>
                        <option value="ollama">Ollama</option>
                        <option value="ollama_server">Ollama Server</option>
                        <option value="openrouter">OpenRouter (Online!)</option>
                    </select>
                </div>
                <div>
                    <label class="uk-form-label">Model</label>
                    <input
                        class="uk-input"
                        type="text"
                        placeholder="Model name"
                        bind:value={filters.model}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label class="uk-form-label">Template ID</label>
                    <input
                        class="uk-input"
                        type="number"
                        placeholder="Template ID"
                        bind:value={filters.template_id}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label class="uk-form-label">Prompting Strategy ID</label>
                    <input
                        class="uk-input"
                        type="number"
                        placeholder="Strategy ID"
                        bind:value={filters.prompting_strategy_id}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label class="uk-form-label">Report ID</label>
                    <input
                        class="uk-input"
                        type="number"
                        placeholder="Report ID"
                        bind:value={filters.report_id}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label class="uk-form-label">Created After</label>
                    <input
                        class="uk-input"
                        type="datetime-local"
                        bind:value={filters.created_after}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label class="uk-form-label">Created Before</label>
                    <input
                        class="uk-input"
                        type="datetime-local"
                        bind:value={filters.created_before}
                        oninput={handleFilterChange}
                    />
                </div>
                <div>
                    <label>
                        <input
                            class="uk-checkbox"
                            type="checkbox"
                            bind:checked={filters.only_incomplete}
                            onchange={handleFilterChange}
                        />
                        Show only incomplete ratings
                    </label>
                </div>
            </div>
            <div class="uk-margin-small-top">
                <button
                    class="uk-button uk-button-default uk-button-small"
                    onclick={handleClearFilters}
                >
                    Clear Filters
                </button>
            </div>
        </div>
    {/if}
    <div class="uk-overflow-auto">
        {#if error}
            <div class="uk-alert uk-alert-danger">
                <p>{error}</p>
            </div>
        {:else if loading && generations.length === 0}
            <div class="uk-text-center uk-padding-small">
                <span uk-spinner></span>
            </div>
        {:else if generations.length === 0}
            <p class="uk-text-muted">No generations available</p>
        {:else}
            <table class="uk-table uk-table-small uk-table-divider">
                <thead>
                    <tr>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("id")}
                                title="Click to sort by ID"
                            >
                                ID{getSortIndicator("id")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("provider")}
                                title="Click to sort by Provider"
                            >
                                Provider{getSortIndicator("provider")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("model")}
                                title="Click to sort by Model"
                            >
                                Model{getSortIndicator("model")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("template_id")}
                                title="Click to sort by Template"
                            >
                                Template{getSortIndicator("template_id")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("prompting_strategy_id")}
                                title="Click to sort by Prompting Strategy"
                            >
                                Prompting Strategy{getSortIndicator("prompting_strategy_id")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("report_id")}
                                title="Click to sort by Report"
                            >
                                Report{getSortIndicator("report_id")}
                            </button>
                        </th>
                        <th>
                            <button
                                class="uk-button uk-button-text uk-text-left uk-padding-remove"
                                onclick={() => handleSort("created_at")}
                                title="Click to sort by Created date"
                            >
                                Created{getSortIndicator("created_at")}
                            </button>
                        </th>
                        <th>Complete Ratings</th>
                    </tr>
                </thead>
                <tbody>
                    {#each generations as gen}
                        <tr
                            class="uk-link-text"
                            class:uk-background-muted={currentGeneration?.id === gen.id}
                            style="cursor: pointer;"
                            onclick={() => loadGeneration(gen.id)}
                        >
                            <td>{gen.id}</td>
                            <td>{gen.provider}</td>
                            <td>{gen.model}</td>
                            <td>
                                {#if gen.template_id}
                                    {getTemplates().find((t) => t.id === gen.template_id)?.name +
                                        " (" +
                                        gen.template_id +
                                        ")" || `Template ${gen.template_id}`}
                                {:else}
                                    <span class="uk-text-muted">Custom</span>
                                {/if}
                            </td>
                            <td>{gen.prompting_strategy_id}</td>
                            <td>{gen.report_id}</td>
                            <td>{new Date(gen.created_at).toLocaleString()}</td>
                            <td>
                                {#if gen.has_complete_ratings}
                                    ✅
                                {/if}
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>

            <nav aria-label="Pagination">
                <ul class="uk-pagination uk-flex-center" uk-margin>
                    <li class:uk-disabled={getPagination().currentPage === 1}>
                        <a
                            href="#"
                            onclick={(e) => {
                                e.preventDefault();
                                handlePageChange(getPagination().currentPage - 1);
                            }}
                            aria-label="Previous page"
                        >
                            <span uk-pagination-previous></span>
                        </a>
                    </li>
                    {#each Array(Math.ceil(getPagination().totalItems / getPagination().itemsPerPage)) as _, i}
                        <li class:uk-active={getPagination().currentPage === i + 1}>
                            <a
                                href="#"
                                onclick={(e) => {
                                    e.preventDefault();
                                    handlePageChange(i + 1);
                                }}
                            >
                                {i + 1}
                            </a>
                        </li>
                    {/each}
                    <li
                        class:uk-disabled={getPagination().currentPage >=
                            Math.ceil(getPagination().totalItems / getPagination().itemsPerPage)}
                    >
                        <a
                            href="#"
                            onclick={(e) => {
                                e.preventDefault();
                                handlePageChange(getPagination().currentPage + 1);
                            }}
                            aria-label="Next page"
                        >
                            <span uk-pagination-next></span>
                        </a>
                    </li>
                </ul>
            </nav>
        {/if}
    </div>
</div>
