<script lang="ts">
    import { onMount } from "svelte";
    import { API_BASE_URL } from "./config";

    interface BackgroundTask {
        id: string;
        task_type: string;
        status: "pending" | "running" | "completed" | "failed";
        created_at: string;
        started_at: string | null;
        completed_at: string | null;
        error_message: string | null;
        progress: number;
        total_items: number | null;
        processed_items: number;
        task_metadata: any;
    }

    interface TasksResponse {
        total: number;
        count: number;
        offset: number;
        tasks: BackgroundTask[];
    }

    let tasks = $state<BackgroundTask[]>([]);
    let loading = $state(false);
    let error = $state<string | null>(null);
    let selectedStatus = $state("all");
    let currentPage = $state(1);
    let pageSize = $state(20);
    let totalTasks = $state(0);

    const statusOptions = [
        { value: "all", label: "All Tasks" },
        { value: "pending", label: "Pending" },
        { value: "running", label: "Running" },
        { value: "completed", label: "Completed" },
        { value: "failed", label: "Failed" },
    ];

    async function loadTasks() {
        loading = true;
        error = null;

        try {
            const offset = (currentPage - 1) * pageSize;
            const params = new URLSearchParams({
                offset: offset.toString(),
                limit: pageSize.toString(),
            });

            if (selectedStatus !== "all") {
                params.append("status", selectedStatus);
            }

            const response = await fetch(`${API_BASE_URL}/tasks/?${params}`);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data: TasksResponse = await response.json();
            tasks = data.tasks;
            totalTasks = data.total;
        } catch (err) {
            error = err instanceof Error ? err.message : "An error occurred";
            console.error("Error loading tasks:", err);
        } finally {
            loading = false;
        }
    }

    function formatDate(dateString: string | null): string {
        if (!dateString) return "-";
        return new Date(dateString).toLocaleString();
    }

    function formatDuration(startTime: string | null, endTime: string | null): string {
        if (!startTime || !endTime) return "-";
        const start = new Date(startTime);
        const end = new Date(endTime);
        const durationMs = end.getTime() - start.getTime();
        const seconds = Math.floor(durationMs / 1000);
        const minutes = Math.floor(seconds / 60);
        const hours = Math.floor(minutes / 60);

        if (hours > 0) {
            return `${hours}h ${minutes % 60}m ${seconds % 60}s`;
        } else if (minutes > 0) {
            return `${minutes}m ${seconds % 60}s`;
        } else {
            return `${seconds}s`;
        }
    }

    function getStatusClass(status: string): string {
        switch (status) {
            case "pending":
                return "uk-label-warning";
            case "running":
                return "uk-label";
            case "completed":
                return "uk-label-success";
            case "failed":
                return "uk-label-danger";
            default:
                return "uk-label";
        }
    }

    function getProgressBarClass(status: string): string {
        switch (status) {
            case "completed":
                return "uk-progress-success";
            case "failed":
                return "uk-progress-danger";
            case "running":
                return "uk-progress-primary";
            default:
                return "";
        }
    }

    function handleStatusChange() {
        currentPage = 1;
        loadTasks();
    }

    function handlePageChange(page: number) {
        currentPage = page;
        loadTasks();
    }

    function getTotalPages(): number {
        return Math.ceil(totalTasks / pageSize);
    }

    onMount(() => {
        loadTasks();
    });

    // Auto-refresh for running/pending tasks
    $effect(() => {
        const hasActive = tasks.some(
            (task) => task.status === "running" || task.status === "pending",
        );
        if (hasActive) {
            const interval = setInterval(() => loadTasks(), 5000);
            return () => clearInterval(interval);
        }
    });
</script>

<div class="uk-container uk-margin-top">
    <h2>Background Tasks</h2>

    <!-- Filters -->
    <div class="uk-margin">
        <div class="uk-grid-small uk-flex-middle" uk-grid>
            <div class="uk-width-auto">
                <label class="uk-form-label" for="status-filter">Status:</label>
            </div>
            <div class="uk-width-auto">
                <select
                    id="status-filter"
                    class="uk-select uk-form-width-medium"
                    bind:value={selectedStatus}
                    onchange={handleStatusChange}
                >
                    {#each statusOptions as option}
                        <option value={option.value}>{option.label}</option>
                    {/each}
                </select>
            </div>
            <div class="uk-width-auto">
                <button class="uk-button uk-button-default uk-button-small" onclick={loadTasks}>
                    <span uk-icon="refresh"></span> Refresh
                </button>
            </div>
        </div>
    </div>

    <!-- Loading state -->
    {#if loading}
        <div class="uk-text-center uk-margin">
            <div uk-spinner></div>
            <p>Loading tasks...</p>
        </div>
    {/if}

    <!-- Error state -->
    {#if error}
        <div class="uk-alert-danger" uk-alert>
            <a class="uk-alert-close" uk-close></a>
            <p>Error: {error}</p>
        </div>
    {/if}

    <!-- Tasks table -->
    {#if !loading && tasks.length > 0}
        <div class="uk-overflow-auto">
            <table class="uk-table uk-table-striped uk-table-hover">
                <thead>
                    <tr>
                        <th>Task ID</th>
                        <th>Type</th>
                        <th>Status</th>
                        <th>Progress</th>
                        <th>Created</th>
                        <th>Started</th>
                        <th>Completed</th>
                        <th>Duration</th>
                        <th>Items</th>
                        <th>Details</th>
                    </tr>
                </thead>
                <tbody>
                    {#each tasks as task}
                        <tr>
                            <td>
                                <code class="uk-text-small">{task.id.substring(0, 8)}...</code>
                            </td>
                            <td>
                                <span class="uk-badge">{task.task_type}</span>
                            </td>
                            <td>
                                <span class="uk-label {getStatusClass(task.status)}">
                                    {task.status.toUpperCase()}
                                </span>
                            </td>
                            <td>
                                <div class="uk-width-small">
                                    <progress
                                        class="uk-progress {getProgressBarClass(task.status)}"
                                        value={task.progress}
                                        max="100"
                                    ></progress>
                                    <div class="uk-text-small uk-text-center">{task.progress}%</div>
                                </div>
                            </td>
                            <td class="uk-text-small">{formatDate(task.created_at)}</td>
                            <td class="uk-text-small">{formatDate(task.started_at)}</td>
                            <td class="uk-text-small">{formatDate(task.completed_at)}</td>
                            <td class="uk-text-small">
                                {formatDuration(task.started_at, task.completed_at)}
                            </td>
                            <td class="uk-text-small">
                                {#if task.total_items}
                                    {task.processed_items}/{task.total_items}
                                {:else}
                                    -
                                {/if}
                            </td>
                            <td>
                                {#if task.error_message}
                                    <span
                                        class="uk-text-danger uk-text-small"
                                        title={task.error_message}
                                    >
                                        <span uk-icon="warning"></span> Error
                                    </span>
                                {:else if task.task_metadata}
                                    <button
                                        class="uk-button uk-button-link uk-button-small"
                                        uk-toggle="target: #metadata-{task.id}"
                                    >
                                        <span uk-icon="info"></span>
                                    </button>
                                    <div id="metadata-{task.id}" uk-modal>
                                        <div class="uk-modal-dialog">
                                            <button
                                                class="uk-modal-close-default"
                                                type="button"
                                                uk-close
                                            ></button>
                                            <div class="uk-modal-header">
                                                <h2 class="uk-modal-title">Task Metadata</h2>
                                            </div>
                                            <div class="uk-modal-body">
                                                <pre class="uk-text-small">{JSON.stringify(
                                                        task.task_metadata,
                                                        null,
                                                        2,
                                                    )}</pre>
                                            </div>
                                        </div>
                                    </div>
                                {/if}
                            </td>
                        </tr>
                    {/each}
                </tbody>
            </table>
        </div>

        <!-- Pagination -->
        {#if getTotalPages() > 1}
            <div class="uk-margin-top">
                <ul class="uk-pagination uk-flex-center">
                    <li class:uk-disabled={currentPage === 1}>
                        <a
                            href="#"
                            onclick={(e) => {
                                e.preventDefault();
                                handlePageChange(currentPage - 1);
                            }}
                        >
                            <span uk-pagination-previous></span>
                        </a>
                    </li>

                    {#each Array(getTotalPages()) as _, i}
                        {@const page = i + 1}
                        <li class:uk-active={currentPage === page}>
                            <a
                                href="#"
                                onclick={(e) => {
                                    e.preventDefault();
                                    handlePageChange(page);
                                }}
                            >
                                {page}
                            </a>
                        </li>
                    {/each}

                    <li class:uk-disabled={currentPage === getTotalPages()}>
                        <a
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
            </div>
        {/if}

        <!-- Summary -->
        <div class="uk-margin-top uk-text-center uk-text-muted">
            <p>Showing {tasks.length} of {totalTasks} tasks</p>
        </div>
    {:else if !loading && tasks.length === 0}
        <div class="uk-text-center uk-margin-large">
            <p class="uk-text-muted">No background tasks found.</p>
        </div>
    {/if}
</div>
