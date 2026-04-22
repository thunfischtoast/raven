<script lang="ts">
    import {
        getProviders,
        getSelectedProvider,
        getSelectedModel,
        setSelectedProvider,
        setSelectedModel,
    } from "./stores/modelStore.svelte";
    import {
        getTemplates,
        getSelectedTemplate,
        setSelectedTemplate,
        loadTemplates,
    } from "./stores/templateStore.svelte";
    import {
        getPromptingStrategies,
        getSelectedPromptingStrategy,
        setSelectedPromptingStrategy,
        loadPromptingStrategies,
    } from "./stores/promptingStrategyStore.svelte";
    import { getCollections, loadCollections } from "./stores/reportStore.svelte";
    import { API_BASE_URL } from "./config";
    import { loadGeneration } from "./stores/generationStore.svelte";

    interface GenerationByReportItem {
        generation_id: number;
        report_id: number;
        provider: string;
        model: string;
        template_id: number;
        prompting_strategy_id: number;
        created_at: string;
        validation_success: boolean;
        total_duration: number;
        eval_duration: number;
        total_ratings: number;
        complete_ratings: number;
        has_complete_rating: boolean;
    }

    interface GenerationsByReportResponse {
        criteria: {
            model: string;
            template_id: number;
            prompting_strategy_id: number;
            provider?: string;
            collection_id?: number;
        };
        total_reports: number;
        generations_by_report: Record<string, GenerationByReportItem>;
    }

    interface AnalysisMatrixItem {
        generation_id?: number;
        has_complete_rating: boolean;
        created_at?: string;
    }

    interface AnalysisMatrixResponse {
        template_id?: number;
        provider?: string;
        collection_id?: number;
        comparison_type: string;
        columns: string[];
        rows: number[];
        matrix: Record<string, Record<string, AnalysisMatrixItem>>;
    }

    let loading = $state(false);
    let error = $state("");
    let data = $state<GenerationsByReportResponse | null>(null);
    let selectedCollection = $state<number | null>(null);
    let matrixData = $state<AnalysisMatrixResponse | null>(null);
    let matrixLoading = $state(false);
    let matrixError = $state("");
    let comparisonType = $state<string>("model");
    let exportFormat = $state<string>("csv");
    let exportLoading = $state(false);
    let exportError = $state("");

    // Load data on mount
    $effect(() => {
        loadTemplates();
        loadPromptingStrategies();
        loadCollections();
    });

    // Reactive values from stores
    const providers = $derived(getProviders());
    const selectedProvider = $derived(getSelectedProvider());
    const selectedModel = $derived(getSelectedModel());
    const templates = $derived(getTemplates());
    const selectedTemplate = $derived(getSelectedTemplate());
    const promptingStrategies = $derived(getPromptingStrategies());
    const selectedPromptingStrategy = $derived(getSelectedPromptingStrategy());
    const collections = $derived(getCollections());

    // Get current provider's models
    const currentProviderModels = $derived(
        providers.find((p) => p.id === selectedProvider)?.models || [],
    );

    async function fetchGenerationsByReport() {
        if (!selectedModel || !selectedTemplate || !selectedPromptingStrategy) {
            error = "Please select model, template, and prompting strategy";
            return;
        }

        loading = true;
        error = "";
        data = null;

        try {
            const params = new URLSearchParams({
                model: selectedModel,
                template_id: selectedTemplate.toString(),
                prompting_strategy_id: selectedPromptingStrategy.toString(),
            });

            if (selectedProvider) {
                params.append("provider", selectedProvider);
            }

            if (selectedCollection) {
                params.append("collection_id", selectedCollection.toString());
            }

            const response = await fetch(
                `${API_BASE_URL}/analysis/generations-by-report?${params}`,
            );

            if (!response.ok) {
                if (response.status === 404) {
                    error = "No generations found for the specified criteria";
                } else {
                    error = `HTTP error! status: ${response.status}`;
                }
                return;
            }

            data = await response.json();
        } catch (err) {
            error = `Error fetching data: ${err instanceof Error ? err.message : "Unknown error"}`;
        } finally {
            loading = false;
        }
    }

    function formatDuration(nanoseconds: number): string {
        const milliseconds = nanoseconds / 1000000;
        if (milliseconds < 1000) {
            return `${milliseconds.toFixed(0)}ms`;
        }
        return `${(milliseconds / 1000).toFixed(1)}s`;
    }

    function formatDate(dateString: string): string {
        return new Date(dateString).toLocaleString();
    }

    async function fetchAnalysisMatrix() {
        matrixLoading = true;
        matrixError = "";
        matrixData = null;

        try {
            const params = new URLSearchParams({
                comparison_type: comparisonType,
            });

            // Only add template_id if selected
            if (selectedTemplate) {
                params.append("template_id", selectedTemplate.toString());
            }

            if (selectedProvider) {
                params.append("provider", selectedProvider);
            }

            if (selectedCollection) {
                params.append("collection_id", selectedCollection.toString());
            }

            const response = await fetch(`${API_BASE_URL}/analysis/matrix?${params}`);

            if (!response.ok) {
                if (response.status === 404) {
                    matrixError = "No data found for the specified criteria";
                } else {
                    matrixError = `HTTP error! status: ${response.status}`;
                }
                return;
            }

            matrixData = await response.json();
        } catch (err) {
            matrixError = `Error fetching matrix data: ${err instanceof Error ? err.message : "Unknown error"}`;
        } finally {
            matrixLoading = false;
        }
    }

    async function handleGenerationClick(generationId: number) {
        try {
            loadGeneration(generationId);
        } catch (err) {
            console.error("Error loading generation:", err);
            // You might want to show an error message to the user
        }
    }

    async function exportDatabase() {
        exportLoading = true;
        exportError = "";

        try {
            const params = new URLSearchParams({
                format: exportFormat,
            });

            const response = await fetch(`${API_BASE_URL}/export/database?${params}`);

            if (!response.ok) {
                exportError = `HTTP error! status: ${response.status}`;
                return;
            }

            // Get the filename from the Content-Disposition header
            const contentDisposition = response.headers.get("Content-Disposition");
            let filename = `database_export_${exportFormat}_${new Date().toISOString().slice(0, 19).replace(/:/g, "-")}.zip`;

            if (contentDisposition) {
                const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
                if (filenameMatch) {
                    filename = filenameMatch[1];
                }
            }

            // Create blob and download
            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement("a");
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        } catch (err) {
            exportError = `Error exporting database: ${err instanceof Error ? err.message : "Unknown error"}`;
        } finally {
            exportLoading = false;
        }
    }
</script>

<div class="uk-container uk-margin-top">
    <h2>Analysis - Generations by Report</h2>

    <div class="uk-card uk-card-default uk-card-body uk-margin">
        <h3 class="uk-card-title">Search Criteria</h3>

        <form
            class="uk-grid-small"
            uk-grid
            onsubmit={(e) => {
                e.preventDefault();
                fetchGenerationsByReport();
            }}
        >
            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="provider">Provider *</label>
                <select
                    class="uk-select"
                    id="provider"
                    value={selectedProvider}
                    onchange={(e) => setSelectedProvider(e.target.value)}
                    required
                >
                    <option value="">Select Provider</option>
                    {#each providers as provider}
                        <option value={provider.id}>{provider.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="model">Model *</label>
                <select
                    class="uk-select"
                    id="model"
                    value={selectedModel}
                    onchange={(e) => setSelectedModel(e.target.value)}
                    disabled={!selectedProvider}
                    required
                >
                    <option value="">Select Model</option>
                    {#each currentProviderModels as model}
                        <option value={model.id}>{model.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="template">Template *</label>
                <select
                    class="uk-select"
                    id="template"
                    value={selectedTemplate || ""}
                    onchange={(e) =>
                        setSelectedTemplate(e.target.value ? parseInt(e.target.value) : null)}
                    required
                >
                    <option value="">Select Template</option>
                    {#each templates as template}
                        <option value={template.id}>{template.id} - {template.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="prompting-strategy">Prompting Strategy *</label>
                <select
                    class="uk-select"
                    id="prompting-strategy"
                    value={selectedPromptingStrategy || ""}
                    onchange={(e) =>
                        setSelectedPromptingStrategy(
                            e.target.value ? parseInt(e.target.value) : null,
                        )}
                    required
                >
                    <option value="">Select Strategy</option>
                    {#each promptingStrategies as strategy}
                        <option value={strategy.id}>{strategy.id}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="collection">Collection (optional)</label>
                <select
                    class="uk-select"
                    id="collection"
                    value={selectedCollection || ""}
                    onchange={(e) =>
                        (selectedCollection = e.target.value ? parseInt(e.target.value) : null)}
                >
                    <option value="">All Collections</option>
                    {#each collections as collection}
                        <option value={collection.id}>{collection.id} - {collection.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-1">
                <button
                    class="uk-button uk-button-primary"
                    type="submit"
                    disabled={loading ||
                        !selectedModel ||
                        !selectedTemplate ||
                        !selectedPromptingStrategy}
                >
                    {loading ? "Loading..." : "Search"}
                </button>
            </div>
        </form>
    </div>

    {#if error}
        <div class="uk-alert-danger" uk-alert>
            <a class="uk-alert-close" uk-close></a>
            <p>{error}</p>
        </div>
    {/if}

    {#if loading}
        <div class="uk-text-center uk-margin">
            <div uk-spinner="ratio: 2"></div>
            <p>Loading generations...</p>
        </div>
    {/if}

    {#if data}
        <div class="uk-card uk-card-default uk-card-body uk-margin">
            <h3 class="uk-card-title">Results</h3>

            <div class="uk-margin">
                <p><strong>Total Reports:</strong> {data.total_reports}</p>
                <p><strong>Model:</strong> {data.criteria.model}</p>
                <p>
                    <strong>Template:</strong>
                    {templates.find((t) => t.id === data.criteria.template_id)?.name ||
                        `ID: ${data.criteria.template_id}`}
                </p>
                <p><strong>Prompting Strategy ID:</strong> {data.criteria.prompting_strategy_id}</p>
                {#if data.criteria.provider}
                    <p><strong>Provider:</strong> {data.criteria.provider}</p>
                {/if}
                {#if data.criteria.collection_id}
                    <p><strong>Collection ID:</strong> {data.criteria.collection_id}</p>
                {/if}
            </div>

            {#if Object.keys(data.generations_by_report).length > 0}
                <div class="uk-overflow-auto">
                    <table class="uk-table uk-table-striped uk-table-hover uk-table-small">
                        <thead>
                            <tr>
                                <th>Report ID</th>
                                <th>Generation ID</th>
                                <th>Provider</th>
                                <th>Created At</th>
                                <th>Validation Success</th>
                                <th>Total Duration</th>
                                <th>Eval Duration</th>
                                <th>Ratings</th>
                                <th>Complete</th>
                            </tr>
                        </thead>
                        <tbody>
                            {#each Object.entries(data.generations_by_report) as [reportId, generation]}
                                <tr>
                                    <td>{generation.report_id}</td>
                                    <td>{generation.generation_id}</td>
                                    <td>{generation.provider}</td>
                                    <td>{formatDate(generation.created_at)}</td>
                                    <td>
                                        <span
                                            class="uk-badge {generation.validation_success
                                                ? 'uk-badge-success'
                                                : 'uk-badge-danger'}"
                                        >
                                            {generation.validation_success ? "Success" : "Failed"}
                                        </span>
                                    </td>
                                    <td>{formatDuration(generation.total_duration)}</td>
                                    <td>{formatDuration(generation.eval_duration)}</td>
                                    <td>{generation.total_ratings}</td>
                                    <td>
                                        {generation.complete_ratings}
                                        {#if generation.has_complete_rating}
                                            <span class="uk-margin-small-left">✅</span>
                                        {/if}
                                    </td>
                                </tr>
                            {/each}
                        </tbody>
                    </table>
                </div>
            {:else}
                <p>No generations found for the specified criteria.</p>
            {/if}
        </div>
    {/if}

    <div class="uk-card uk-card-default uk-card-body uk-margin">
        <h3 class="uk-card-title">Analysis Matrix</h3>

        <form
            class="uk-grid-small"
            uk-grid
            onsubmit={(e) => {
                e.preventDefault();
                fetchAnalysisMatrix();
            }}
        >
            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="comparison-type">Comparison Type *</label>
                <select
                    class="uk-select"
                    id="comparison-type"
                    value={comparisonType}
                    onchange={(e) => (comparisonType = e.target.value)}
                    required
                >
                    <option value="model">Models vs Reports</option>
                    <option value="strategy">Strategies vs Reports</option>
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="matrix-provider">Provider (optional)</label>
                <select
                    class="uk-select"
                    id="matrix-provider"
                    value={selectedProvider}
                    onchange={(e) => setSelectedProvider(e.target.value)}
                >
                    <option value="">All Providers</option>
                    {#each providers as provider}
                        <option value={provider.id}>{provider.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="matrix-template">Template (optional)</label>
                <select
                    class="uk-select"
                    id="matrix-template"
                    value={selectedTemplate || ""}
                    onchange={(e) =>
                        setSelectedTemplate(e.target.value ? parseInt(e.target.value) : null)}
                >
                    <option value="">All Templates</option>
                    {#each templates as template}
                        <option value={template.id}>{template.id} - {template.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-4@m">
                <label class="uk-form-label" for="matrix-collection">Collection (optional)</label>
                <select
                    class="uk-select"
                    id="matrix-collection"
                    value={selectedCollection || ""}
                    onchange={(e) =>
                        (selectedCollection = e.target.value ? parseInt(e.target.value) : null)}
                >
                    <option value="">All Collections</option>
                    {#each collections as collection}
                        <option value={collection.id}>{collection.id} - {collection.name}</option>
                    {/each}
                </select>
            </div>

            <div class="uk-width-1-1">
                <button class="uk-button uk-button-primary" type="submit" disabled={matrixLoading}>
                    {matrixLoading ? "Loading..." : "Generate Matrix"}
                </button>
            </div>
        </form>

        {#if matrixError}
            <div class="uk-alert-danger uk-margin" uk-alert>
                <a class="uk-alert-close" uk-close></a>
                <p>{matrixError}</p>
            </div>
        {/if}

        {#if matrixLoading}
            <div class="uk-text-center uk-margin">
                <div uk-spinner="ratio: 2"></div>
                <p>Loading matrix...</p>
            </div>
        {/if}

        {#if matrixData}
            <div class="uk-margin">
                <p>
                    <strong>Comparison:</strong>
                    {matrixData.comparison_type === "model"
                        ? "Models vs Reports"
                        : "Strategies vs Reports"}
                </p>
                {#if matrixData.template_id}
                    <p>
                        <strong>Template:</strong>
                        {templates.find((t) => t.id === matrixData.template_id)?.name ||
                            `ID: ${matrixData.template_id}`}
                    </p>
                {:else}
                    <p><strong>Template:</strong> All Templates</p>
                {/if}
                {#if matrixData.provider}
                    <p><strong>Provider:</strong> {matrixData.provider}</p>
                {/if}
                {#if matrixData.collection_id}
                    <p><strong>Collection ID:</strong> {matrixData.collection_id}</p>
                {/if}
                <p>
                    <strong
                        >{matrixData.comparison_type === "model" ? "Models" : "Strategies"}:</strong
                    >
                    {matrixData.columns.length}
                </p>
                <p><strong>Reports:</strong> {matrixData.rows.length}</p>
            </div>

            {#if matrixData.columns.length > 0 && matrixData.rows.length > 0}
                <div class="uk-overflow-auto">
                    <table class="uk-table uk-table-striped uk-table-hover uk-table-small">
                        <thead>
                            <tr>
                                <th
                                    >Report ID / {matrixData.comparison_type === "model"
                                        ? "Model"
                                        : "Strategy"}</th
                                >
                                {#each matrixData.columns as column}
                                    <th class="uk-text-center">
                                        {matrixData.comparison_type === "model"
                                            ? column
                                            : `Strategy ${column}`}
                                    </th>
                                {/each}
                            </tr>
                        </thead>
                        <tbody>
                            {#each matrixData.rows as reportId}
                                <tr>
                                    <td><strong>Report {reportId}</strong></td>
                                    {#each matrixData.columns as column}
                                        {@const item =
                                            matrixData.matrix[reportId.toString()]?.[column]}
                                        <td class="uk-text-center">
                                            {#if item?.generation_id}
                                                <button
                                                    class="uk-button uk-button-link uk-text-primary generation-link"
                                                    onclick={() =>
                                                        handleGenerationClick(item.generation_id)}
                                                    title="Click to view generation {item.generation_id}"
                                                >
                                                    {item.generation_id}
                                                    {#if item.has_complete_rating}
                                                        <span class="uk-text-success">✅</span>
                                                    {/if}
                                                </button>
                                            {:else}
                                                <span class="uk-text-muted">-</span>
                                            {/if}
                                        </td>
                                    {/each}
                                </tr>
                            {/each}
                        </tbody>
                    </table>
                </div>
            {:else}
                <p>No data available for the matrix.</p>
            {/if}
        {/if}
    </div>

    <div class="uk-card uk-card-default uk-card-body uk-margin">
        <h3 class="uk-card-title">Database Export</h3>
        <p class="uk-text-muted">
            Export all database tables to a ZIP archive containing files in your chosen format.
        </p>

        <form
            class="uk-grid-small"
            uk-grid
            onsubmit={(e) => {
                e.preventDefault();
                exportDatabase();
            }}
        >
            <div class="uk-width-1-3@m">
                <label class="uk-form-label" for="export-format">Export Format</label>
                <select
                    class="uk-select"
                    id="export-format"
                    value={exportFormat}
                    onchange={(e) => (exportFormat = e.target.value)}
                    required
                >
                    <option value="csv">CSV</option>
                    <option value="excel">Excel</option>
                    <option value="parquet">Parquet</option>
                </select>
            </div>

            <div class="uk-width-1-1">
                <button
                    class="uk-button uk-button-secondary"
                    type="submit"
                    disabled={exportLoading}
                >
                    {exportLoading
                        ? "Exporting..."
                        : `Export Database (${exportFormat.toUpperCase()})`}
                </button>
            </div>
        </form>

        {#if exportError}
            <div class="uk-alert-danger uk-margin" uk-alert>
                <a class="uk-alert-close" uk-close></a>
                <p>{exportError}</p>
            </div>
        {/if}

        {#if exportLoading}
            <div class="uk-text-center uk-margin">
                <div uk-spinner="ratio: 1"></div>
                <p>Preparing database export...</p>
            </div>
        {/if}
    </div>
</div>

<style>
    .generation-link {
        padding: 0 !important;
        margin: 0 !important;
        text-decoration: none !important;
        font-weight: normal !important;
        min-height: auto !important;
        line-height: inherit !important;
    }

    .generation-link:hover {
        text-decoration: underline !important;
        background: none !important;
    }
</style>
