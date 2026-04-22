<script lang="ts">
    import MainView from "./lib/MainView.svelte";
    import ReportsView from "./lib/ReportsView.svelte";
    import TemplateView from "./lib/TemplateView.svelte";
    import TasksView from "./lib/TasksView.svelte";
    import AnalysisView from "./lib/AnalysisView.svelte";
    import UserComponent from "./lib/UserComponent.svelte";

    let activeTab = $state("main");
</script>

<main>
    <nav class="uk-navbar-container" uk-navbar>
        <div class="uk-navbar-left">
            <ul class="uk-tab" uk-tab style="border-bottom: none;">
                <li class:uk-active={activeTab === "main"}>
                    <a
                        href="#"
                        onclick={(e) => {
                            e.preventDefault();
                            activeTab = "main";
                        }}
                    >
                        <span uk-icon="home" style="margin-right: 8px;"></span>
                        Generations
                    </a>
                </li>
                <li class:uk-active={activeTab === "template"}>
                    <a
                        href="#"
                        onclick={(e) => {
                            e.preventDefault();
                            activeTab = "template";
                        }}
                    >
                        <span uk-icon="file-text" style="margin-right: 8px;"></span>
                        Templates
                    </a>
                </li>
                <li class:uk-active={activeTab === "reports"}>
                    <a
                        href="#"
                        onclick={(e) => {
                            e.preventDefault();
                            activeTab = "reports";
                        }}
                    >
                        <span uk-icon="database" style="margin-right: 8px;"></span>
                        Reports
                    </a>
                </li>
                <li class:uk-active={activeTab === "analysis"}>
                    <a
                        href="#"
                        onclick={(e) => {
                            e.preventDefault();
                            activeTab = "analysis";
                        }}
                    >
                        <span uk-icon="graph" style="margin-right: 8px;"></span>
                        Analysis
                    </a>
                </li>
                <li class:uk-active={activeTab === "tasks"}>
                    <a
                        href="#"
                        onclick={(e) => {
                            e.preventDefault();
                            activeTab = "tasks";
                        }}
                    >
                        <span uk-icon="cog" style="margin-right: 8px;"></span>
                        Tasks
                    </a>
                </li>
            </ul>
        </div>
        <div class="uk-navbar-right">
            <UserComponent />
        </div>
    </nav>

    <div class="uk-container uk-container-expand uk-margin-top">
        {#if activeTab === "main"}
            <MainView />
        {:else if activeTab === "template"}
            <TemplateView />
        {:else if activeTab === "reports"}
            <ReportsView />
        {:else if activeTab === "analysis"}
            <AnalysisView />
        {:else if activeTab === "tasks"}
            <TasksView />
        {/if}
    </div>
</main>

<style>
</style>
