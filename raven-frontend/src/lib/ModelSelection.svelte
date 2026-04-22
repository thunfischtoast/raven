<script lang="ts">
    import { onMount } from "svelte";
    import {
        getSelectedProvider,
        getSelectedModel,
        getProviders,
        getLoading,
        getError,
        setSelectedProvider,
        setSelectedModel,
        setProviders,
        setError,
    } from "./stores/modelStore.svelte";

    let selectedModel = $derived(getSelectedModel());
    let providers = $derived(getProviders());
    let loading = $derived(getLoading());
    let error = $derived(getError());

    interface ApiResponse {
        providers: Array<{
            id: string;
            name: string;
            description: string;
            models: Array<{
                id: string;
                name: string;
            }>;
        }>;
    }

    import { API_BASE_URL } from "./config";

    onMount(async () => {
        try {
            const response = await fetch(`${API_BASE_URL}/providers`);
            if (!response.ok) {
                throw new Error("Failed to fetch providers");
            }
            const data: ApiResponse = await response.json();
            setProviders(data.providers);
        } catch (e) {
            setError(e instanceof Error ? e.message : "An error occurred");
        }
    });

    let selectedProviderData = $derived(providers.find((p) => p.id === getSelectedProvider()));
    let availableModels = $derived(selectedProviderData?.models || []);

    $effect(() => {
        if (!availableModels.find((m) => m.id === selectedModel)) {
            setSelectedModel("");
        }
    });
</script>

<div class="uk-card uk-card-default uk-card-body">
    <h4 class="uk-card-title">Model Selection</h4>

    {#if loading}
        <div class="uk-text-center">
            <div uk-spinner></div>
            <p>Loading providers...</p>
        </div>
    {:else if error}
        <div class="uk-alert uk-alert-danger">
            <p>{error}</p>
        </div>
    {:else}
        <div class="uk-margin">
            <label class="uk-form-label" for="provider">Provider</label>
            <select
                id="provider"
                class="uk-select uk-form-width-medium"
                value={getSelectedProvider()}
                onchange={(e) => setSelectedProvider(e.currentTarget.value)}
            >
                <option value="">Select a provider...</option>
                {#each providers as provider}
                    <option value={provider.id}>{provider.name}</option>
                {/each}
            </select>
            {#if selectedProviderData}
                <p class="uk-text-small uk-text-muted">{selectedProviderData.description}</p>
            {/if}
        </div>

        <div class="uk-margin">
            <label class="uk-form-label" for="model">Model</label>
            <select
                id="model"
                class="uk-select uk-form-width-medium"
                value={selectedModel}
                onchange={(e) => setSelectedModel(e.currentTarget.value)}
                disabled={!getSelectedProvider()}
            >
                <option value="">Select a model...</option>
                {#each availableModels as model}
                    <option value={model.id}>{model.name}</option>
                {/each}
            </select>
        </div>
    {/if}
</div>
