export interface Model {
    id: string;
    name: string;
}

export interface Provider {
    id: string;
    name: string;
    description: string;
    models: Model[];
}

let selectedProvider = $state("");
let selectedModel = $state("");
let providers = $state<Provider[]>([]);
let loading = $state(true);
let error = $state<string | null>(null);

export function getSelectedProvider() {
    return selectedProvider;
}

export function getSelectedModel() {
    return selectedModel;
}

export function getProviders() {
    return providers;
}

export function getLoading() {
    return loading;
}

export function getError() {
    return error;
}

export function setSelectedProvider(providerId: string) {
    selectedProvider = providerId;
    selectedModel = ""; // Reset model when provider changes
}

export function setSelectedModel(modelId: string) {
    selectedModel = modelId;
}

export function setProviders(newProviders: Provider[]) {
    providers = newProviders;
    loading = false;
}

export function setError(newError: string) {
    error = newError;
    loading = false;
}
