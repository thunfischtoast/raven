<script lang="ts">
    import ModelSelection from "./ModelSelection.svelte";
    import Template from "./Template.svelte";
    import PromptingStrategy from "./PromptingStrategy.svelte";
    import {
        getTemplateMode,
        getSelectedTemplate,
        getTemplateString,
        setTemplateMode,
        setSelectedTemplate,
        setTemplateString,
        getCurrentTemplateText,
    } from "./stores/templateStore.svelte";
    import {
        getActiveBefundtextId,
        getBefundtext,
        setBefundtext,
        setActiveBefundtextId,
        CUSTOM_BEFUNDTEXT_ID,
    } from "./stores/reportStore.svelte";
    import {
        getCurrentGeneration,
        setCurrentGeneration,
        getHoveredValue,
        getHighlightAllActive,
        getKeyColorMap,
    } from "./stores/generationStore.svelte";
    import {
        getSelectedProvider,
        getSelectedModel,
        setSelectedProvider,
        setSelectedModel,
    } from "./stores/modelStore.svelte";
    import {
        getSelectedPromptingStrategy,
        setSelectedPromptingStrategy,
    } from "./stores/promptingStrategyStore.svelte";
    import TextSelector from "./components/TextSelector.svelte";
    import SaveModal from "./components/SaveModal.svelte";
    import { API_BASE_URL } from "./config";

    let befundtext = $derived(getBefundtext());
    let currentGeneration = $derived(getCurrentGeneration());
    let hoveredKey = $derived(getHoveredValue());
    let activeBefundtextID = $derived(getActiveBefundtextId());
    let highlightAllActive = $derived(getHighlightAllActive());
    let keyColorMap = $derived(getKeyColorMap());
    let showSaveModal = $state(false);
    let optionsText = $state('{"num_ctx": 16384}');
    let optionsValid = $state(true);
    let optionsError = $state("");
    let tokenCount = $state<number | null>(null);
    let tokenCountLoading = $state(false);
    let tokenCountError = $state("");

    function validateOptions(text: string) {
        if (text.trim() === "") {
            optionsValid = true;
            optionsError = "";
            return;
        }

        try {
            JSON.parse(text);
            optionsValid = true;
            optionsError = "";
        } catch (error) {
            optionsValid = false;
            optionsError = error instanceof Error ? error.message : "Invalid JSON";
        }
    }

    function handleOptionsInput(e: Event) {
        const target = e.currentTarget as HTMLTextAreaElement;
        optionsText = target.value;
        validateOptions(optionsText);
    }

    function highlightText(text: string, searchValue: string | null) {
        if (!searchValue) return text;

        // First, temporarily replace any existing HTML tags to avoid conflicts
        const htmlPlaceholders = new Map();
        let placeholderCounter = 0;
        let tempText = text.replace(/<[^>]+>/g, (match) => {
            const placeholder = `__HTML_PLACEHOLDER_${placeholderCounter++}__`;
            htmlPlaceholders.set(placeholder, match);
            return placeholder;
        });

        // Collect all highlighting ranges first to avoid overlapping marks
        const highlights: Array<{ start: number; end: number; text: string }> = [];

        // First try to find perfect matches for the complete searchValue
        if (searchValue.length >= 3) {
            // Create pattern that matches the complete value, ignoring newlines
            // First escape special regex characters, then replace whitespace with flexible pattern
            const escapedValue = searchValue.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
            const flexibleWhitespaceValue = escapedValue.replace(/\s+/g, "\\s+");
            const perfectMatchRegex = new RegExp(`(${flexibleWhitespaceValue})`, "gi");

            let foundPerfectMatch = false;
            let match;
            while ((match = perfectMatchRegex.exec(tempText)) !== null) {
                highlights.push({
                    start: match.index,
                    end: match.index + match[0].length,
                    text: match[0],
                });
                foundPerfectMatch = true;

                // Prevent infinite loop for zero-length matches
                if (match.index === perfectMatchRegex.lastIndex) {
                    perfectMatchRegex.lastIndex++;
                }
            }

            // If we found perfect matches, skip sentence-by-sentence processing
            if (foundPerfectMatch) {
                // Skip to the end - we're done
            } else {
                // If no perfect match found, fall back to sentence-by-sentence highlighting
                const sentences = searchValue
                    .split(".")
                    .map((s) => s.trim())
                    .filter((s) => s.length > 0);

                for (const sentence of sentences) {
                    // Check for exact matches first (ignoring linebreaks)
                    const exactPattern = sentence
                        .replace(/[.*+-?^${}()|[\]\\]/g, "\\$&")
                        .replace(/\s+/g, "\\s+");
                    const exactRegex = new RegExp(`(${exactPattern})`, "gi");

                    let sentenceMatch;
                    while ((sentenceMatch = exactRegex.exec(tempText)) !== null) {
                        highlights.push({
                            start: sentenceMatch.index,
                            end: sentenceMatch.index + sentenceMatch[0].length,
                            text: sentenceMatch[0],
                        });

                        // Prevent infinite loop for zero-length matches
                        if (sentenceMatch.index === exactRegex.lastIndex) {
                            exactRegex.lastIndex++;
                        }
                    }

                    // If we found exact matches for this sentence, skip word-based highlighting for this sentence
                    if (sentenceMatch) continue;

                    // If no exact match, fall back to word-based highlighting
                    // Split sentence into words, remove special characters, and filter for words longer than 3 chars
                    const words = sentence
                        .toLowerCase()
                        .split(/\s+/)
                        .map((word) => word.replace(/[^a-zA-ZäöüÄÖÜß]/g, ""))
                        .filter((word) => word.length > 3);

                    if (words.length > 0) {
                        // Create regex pattern that matches any of the filtered words
                        const pattern = words
                            .map((word) => `\\b${word.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`)
                            .join("|");
                        const regex = new RegExp(`(${pattern})`, "gi");

                        let wordMatch;
                        while ((wordMatch = regex.exec(tempText)) !== null) {
                            highlights.push({
                                start: wordMatch.index,
                                end: wordMatch.index + wordMatch[0].length,
                                text: wordMatch[0],
                            });

                            // Prevent infinite loop for zero-length matches
                            if (wordMatch.index === regex.lastIndex) {
                                regex.lastIndex++;
                            }
                        }
                    }
                }
            }
        }

        // Sort highlights by start position (descending) to apply from end to beginning
        highlights.sort((a, b) => b.start - a.start);

        // Remove overlapping highlights (keep the first one found)
        const filteredHighlights = [];
        for (const highlight of highlights) {
            const hasOverlap = filteredHighlights.some(
                (existing) => highlight.start < existing.end && highlight.end > existing.start,
            );
            if (!hasOverlap) {
                filteredHighlights.push(highlight);
            }
        }

        // Apply highlights from end to beginning to preserve indices
        let result = tempText;
        for (const highlight of filteredHighlights) {
            const before = result.substring(0, highlight.start);
            const highlighted = `<mark>${highlight.text}</mark>`;
            const after = result.substring(highlight.end);
            result = before + highlighted + after;
        }

        // Restore HTML placeholders
        for (const [placeholder, originalHtml] of htmlPlaceholders) {
            result = result.replace(placeholder, originalHtml);
        }

        return result;
    }

    function highlightAllKeysInText(text: string) {
        if (!highlightAllActive || keyColorMap.size === 0) return text;

        // Collect all highlighting ranges first
        const highlights: Array<{ start: number; end: number; color: string; text: string }> = [];

        for (const [key, color] of keyColorMap.entries()) {
            if (!currentGeneration?.result_parsed) continue;

            try {
                const responseData =
                    typeof currentGeneration.result_parsed === "string"
                        ? JSON.parse(currentGeneration.result_parsed)
                        : currentGeneration.result_parsed;

                // Navigate to the nested value using the key path
                const keyParts = key.split(".");
                let current = responseData;

                for (const part of keyParts) {
                    if (current && typeof current === "object") {
                        if (
                            current[part] &&
                            typeof current[part] === "object" &&
                            current[part].value !== undefined
                        ) {
                            // This is the new structure with value/source
                            current = current[part];
                            break;
                        } else {
                            current = current[part];
                        }
                    } else {
                        current = undefined;
                        break;
                    }
                }

                // Try to find perfect matches for complete values first
                const valuesToTry = [];

                // If we found the value object, add source and value
                if (current && typeof current === "object" && current.value !== undefined) {
                    // Add source value if it exists
                    if (current.source && typeof current.source === "string") {
                        valuesToTry.push(current.source);
                    }
                    // Add the field value itself if it's a string
                    if (current.value && typeof current.value === "string") {
                        valuesToTry.push(current.value);
                    }
                }

                // For each complete value, try to find perfect matches first
                for (const completeValue of valuesToTry) {
                    if (completeValue.length < 3) continue; // Skip very short values

                    // Create pattern that matches the complete value, ignoring newlines
                    // First escape special regex characters, then replace whitespace with flexible pattern
                    const escapedValue = completeValue.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
                    const flexibleWhitespaceValue = escapedValue.replace(/\s+/g, "\\s+");
                    const perfectMatchRegex = new RegExp(flexibleWhitespaceValue, "gi");

                    let foundPerfectMatch = false;
                    let match;
                    while ((match = perfectMatchRegex.exec(text)) !== null) {
                        highlights.push({
                            start: match.index,
                            end: match.index + match[0].length,
                            color: color,
                            text: match[0],
                        });
                        foundPerfectMatch = true;

                        // Prevent infinite loop for zero-length matches
                        if (match.index === perfectMatchRegex.lastIndex) {
                            perfectMatchRegex.lastIndex++;
                        }
                    }

                    // If we found perfect matches, skip sentence-by-sentence processing for this value
                    if (foundPerfectMatch) {
                        continue;
                    }

                    // If no perfect match found, fall back to sentence-by-sentence highlighting
                    const sentences = completeValue
                        .split(".")
                        .map((s) => s.trim())
                        .filter((s) => s.length > 0);

                    for (const sentence of sentences) {
                        if (sentence.length < 3) continue; // Skip very short sentences

                        const escapedSentence = sentence.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
                        const sentenceRegex = new RegExp(escapedSentence, "gi");

                        let sentenceMatch;
                        while ((sentenceMatch = sentenceRegex.exec(text)) !== null) {
                            highlights.push({
                                start: sentenceMatch.index,
                                end: sentenceMatch.index + sentenceMatch[0].length,
                                color: color,
                                text: sentenceMatch[0],
                            });

                            // Prevent infinite loop for zero-length matches
                            if (sentenceMatch.index === sentenceRegex.lastIndex) {
                                sentenceRegex.lastIndex++;
                            }
                        }
                    }
                }
            } catch (e) {
                console.error("Error highlighting key:", key, e);
            }
        }

        // Sort highlights by start position (descending) to apply from end to beginning
        highlights.sort((a, b) => b.start - a.start);

        // Remove overlapping highlights (keep the first one found)
        const filteredHighlights = [];
        for (const highlight of highlights) {
            const hasOverlap = filteredHighlights.some(
                (existing) => highlight.start < existing.end && highlight.end > existing.start,
            );
            if (!hasOverlap) {
                filteredHighlights.push(highlight);
            }
        }

        // Apply highlights from end to beginning to preserve indices
        let result = text;
        for (const highlight of filteredHighlights) {
            const before = result.substring(0, highlight.start);
            const highlighted = `<span style="background-color: ${highlight.color}; font-weight: bold;">${highlight.text}</span>`;
            const after = result.substring(highlight.end);
            result = before + highlighted + after;
        }

        return result;
    }

    function getDisplayText() {
        if (!currentGeneration) return befundtext;

        let text = currentGeneration.input_text;

        // Only apply color highlighting for all keys if we're not hovering over a specific key
        if (!hoveredKey) {
            text = highlightAllKeysInText(text);
        }

        // Apply hover highlighting (which uses <mark> tags)
        const searchValue = getSearchValueForHighlighting(hoveredKey);
        if (searchValue) {
            text = highlightText(text, searchValue);
        }

        return text;
    }

    function getSearchValueForHighlighting(hoveredKey: string | null) {
        if (!hoveredKey || !currentGeneration?.result_parsed) return null;

        try {
            const responseData =
                typeof currentGeneration.result_parsed === "string"
                    ? JSON.parse(currentGeneration.result_parsed)
                    : currentGeneration.result_parsed;

            // Navigate to the nested value using the key path
            const keyParts = hoveredKey.split(".");
            let current = responseData;

            for (const part of keyParts) {
                if (current && typeof current === "object") {
                    if (
                        current[part] &&
                        typeof current[part] === "object" &&
                        current[part].value !== undefined
                    ) {
                        // This is the new structure with value/source
                        current = current[part];
                        break;
                    } else {
                        current = current[part];
                    }
                } else {
                    current = undefined;
                    break;
                }
            }

            // If we found the value object, check for source first, then value
            if (current && typeof current === "object" && current.value !== undefined) {
                // Use source if available, otherwise use value
                if (current.source && typeof current.source === "string") {
                    return current.source;
                }
                if (current.value && typeof current.value === "string") {
                    return current.value;
                }
            }

            // Fallback to the key name
            return hoveredKey;
        } catch (e) {
            console.error("Error parsing response data for highlighting:", e);
            return hoveredKey;
        }
    }

    function getNestedValue(obj: any, path: string): any {
        return path.split(".").reduce((current, key) => {
            if (current && typeof current === "object") {
                // Check if this is the new structure with value/source
                if (
                    current[key] &&
                    typeof current[key] === "object" &&
                    current[key].value !== undefined
                ) {
                    return current[key].value;
                }
                return current[key];
            }
            return undefined;
        }, obj);
    }

    function handleClear() {
        setBefundtext("");
        setTemplateString("");
        setCurrentGeneration(null);
        // No need to explicitly set activeBefundtextID as setBefundtext will set it to CUSTOM_BEFUNDTEXT_ID
    }

    async function handleGenerate() {
        // Validate inputs
        if (getTemplateMode() === "predefined" && getSelectedTemplate() === null) {
            alert("Please select a template first");
            return;
        }

        // Get input values
        const template = getCurrentTemplateText();
        const provider = getSelectedProvider();
        const model = getSelectedModel();

        // Show loading spinner
        const spinner = document.getElementById("loading-spinner");
        if (spinner) spinner.hidden = false;

        try {
            // Prepare request body
            const requestBody: any = {
                input_text: befundtext,
                template: template,
                provider: provider,
                model: model,
                prompting_id: getSelectedPromptingStrategy() || 2,
            };

            // Add report_id if a specific report is selected (not custom text)
            if (activeBefundtextID !== CUSTOM_BEFUNDTEXT_ID && activeBefundtextID !== null) {
                requestBody.report_id = activeBefundtextID;
            }

            // Add template_id for predefined templates
            if (getTemplateMode() === "predefined") {
                requestBody.template_id = getSelectedTemplate();
            }

            // Add options if provided and valid
            if (optionsText.trim() !== "" && optionsValid) {
                try {
                    requestBody.options = JSON.parse(optionsText);
                } catch (error) {
                    // This shouldn't happen since we validate, but just in case
                    console.warn("Failed to parse options JSON:", error);
                }
            }

            // Make API request
            const response = await fetch(`${API_BASE_URL}/generations/generate`, {
                method: "POST",
                body: JSON.stringify(requestBody),
                headers: {
                    "Content-type": "application/json; charset=UTF-8",
                },
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`Generation failed (${response.status}): ${errorText}`);
            }

            const data = await response.json();

            // Update the generation store with the result
            if (data.generation) {
                const gen = data.generation;
                gen.result_parsed = data.result_parsed;
                setCurrentGeneration(gen);
            }
        } catch (error) {
            console.error("Generation error:", error);
            alert(error instanceof Error ? error.message : "An error occurred during generation");
        } finally {
            // Hide loading spinner
            if (spinner) spinner.hidden = true;
        }
    }

    async function handleGenerateBackground() {
        // Validate inputs
        if (getTemplateMode() === "predefined" && getSelectedTemplate() === null) {
            alert("Please select a template first");
            return;
        }

        // Get input values
        const template = getCurrentTemplateText();
        const provider = getSelectedProvider();
        const model = getSelectedModel();

        // Show loading spinner
        const spinner = document.getElementById("loading-spinner");
        if (spinner) spinner.hidden = false;

        try {
            // Prepare request body
            const requestBody: any = {
                input_text: befundtext,
                template: template,
                provider: provider,
                model: model,
                prompting_id: getSelectedPromptingStrategy() || 2,
            };

            // Add report_id if a specific report is selected (not custom text)
            if (activeBefundtextID !== CUSTOM_BEFUNDTEXT_ID && activeBefundtextID !== null) {
                requestBody.report_id = activeBefundtextID;
            }

            // Add template_id for predefined templates
            if (getTemplateMode() === "predefined") {
                requestBody.template_id = getSelectedTemplate();
            }

            // Add options if provided and valid
            if (optionsText.trim() !== "" && optionsValid) {
                try {
                    requestBody.options = JSON.parse(optionsText);
                } catch (error) {
                    // This shouldn't happen since we validate, but just in case
                    console.warn("Failed to parse options JSON:", error);
                }
            }

            // Make API request
            const response = await fetch(`${API_BASE_URL}/generations/generate_background`, {
                method: "POST",
                body: JSON.stringify(requestBody),
                headers: {
                    "Content-type": "application/json; charset=UTF-8",
                },
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`Generation failed (${response.status}): ${errorText}`);
            }

            const data = await response.json();

            // Show a success message
            alert(data.message || "Generation task queued successfully");
        } catch (error) {
            console.error("Generation error:", error);
            alert(error instanceof Error ? error.message : "An error occurred during generation");
        } finally {
            // Hide loading spinner
            if (spinner) spinner.hidden = true;
        }
    }

    function handleUseAsNew() {
        if (currentGeneration) {
            const reportId = currentGeneration.report_id;
            setBefundtext(currentGeneration.input_text);
            setSelectedProvider(currentGeneration.provider);
            setSelectedModel(currentGeneration.model);
            // Preserve the report reference if it exists
            if (reportId) {
                setActiveBefundtextId(reportId);
            }
            setCurrentGeneration(null);
        }
    }

    function handleSave() {
        if (!befundtext.trim()) {
            alert("Please enter some text before saving");
            return;
        }
        showSaveModal = true;
    }

    function handleSaveComplete() {
        showSaveModal = false;
        // Optionally show a success message
        alert("Report saved successfully!");
    }

    async function handleTokenCount() {
        if (!befundtext.trim()) {
            alert("Please enter some text first");
            return;
        }

        const model = getSelectedModel();
        if (!model) {
            alert("Please select a model first");
            return;
        }

        tokenCountLoading = true;
        tokenCountError = "";
        tokenCount = null;

        try {
            const template = getCurrentTemplateText();
            const response = await fetch(`${API_BASE_URL}/generations/get_token_count`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({
                    input_text: befundtext,
                    template: template,
                    model: model,
                    prompting_id: getSelectedPromptingStrategy() || 2,
                }),
            });

            if (!response.ok) {
                const errorText = await response.text();
                throw new Error(`Token count failed (${response.status}): ${errorText}`);
            }

            const data = await response.json();
            tokenCount = data.token_count;
        } catch (error) {
            console.error("Token count error:", error);
            tokenCountError = error instanceof Error ? error.message : "An error occurred";
        } finally {
            tokenCountLoading = false;
        }
    }

    let isGenerateEnabled = $derived(
        befundtext.trim() !== "" &&
            ((getTemplateMode() === "custom" && getTemplateString().trim() !== "") ||
                (getTemplateMode() === "predefined" && getSelectedTemplate() !== null)) &&
            optionsValid,
    );
</script>

<div class="uk-margin">
    <TextSelector>
        <!-- Befundtext Section -->
        <div class="uk-margin-bottom">
            <h4 class="uk-heading-divider">
                Report (ID: {activeBefundtextID != null ? activeBefundtextID : "N/A"})
            </h4>

            {#if currentGeneration}
                <div
                    class="uk-padding-small uk-background-muted"
                    style="border-radius: var(--radius); border: 1px solid var(--border-color);"
                >
                    <pre
                        class="uk-margin-remove"
                        style="white-space: pre-wrap; word-wrap: break-word;">{@html getDisplayText()}</pre>
                </div>
            {:else}
                <textarea
                    class="uk-textarea"
                    rows="25"
                    cols="140"
                    placeholder="Enter report here..."
                    value={befundtext}
                    oninput={(e) => setBefundtext(e.currentTarget.value)}
                    disabled={activeBefundtextID !== CUSTOM_BEFUNDTEXT_ID &&
                        activeBefundtextID !== null}
                ></textarea>
                {#if activeBefundtextID !== CUSTOM_BEFUNDTEXT_ID && activeBefundtextID !== null}
                    <div class="uk-text-meta uk-margin-small-top">
                        This text is locked to report #{activeBefundtextID}. Clear to edit.
                    </div>
                {/if}
            {/if}
        </div>

        {#if !currentGeneration}
            <Template />
            <PromptingStrategy />
            <ModelSelection />

            <!-- Options Section -->
            <div class="uk-margin-bottom">
                <h4 class="uk-heading-divider">Options</h4>
                <textarea
                    class="uk-textarea"
                    rows="4"
                    placeholder="Optional JSON dictionary (e.g., &#123;&quot;temperature&quot;: 0.7, &quot;num_ctx&quot;: 8192&#125;)"
                    value={optionsText}
                    oninput={handleOptionsInput}
                    class:uk-form-danger={!optionsValid}
                ></textarea>
                {#if !optionsValid}
                    <div class="uk-text-danger uk-text-small uk-margin-small-top">
                        Invalid JSON: {optionsError}
                    </div>
                {/if}
                {#if optionsText.trim() !== "" && optionsValid}
                    <div class="uk-text-success uk-text-small uk-margin-small-top">
                        ✓ Valid JSON
                    </div>
                {/if}
            </div>
        {/if}

        <div class="uk-flex uk-flex-wrap uk-flex-middle" style="gap: 8px; margin: 16px 0;">
            <input
                class="uk-button uk-button-primary"
                id="generate-button"
                type="button"
                value="Generate"
                disabled={!isGenerateEnabled}
                onclick={handleGenerate}
            />

            <input
                class="uk-button uk-button-secondary"
                id="generate-background-button"
                type="button"
                value="Generate (Background)"
                disabled={!isGenerateEnabled}
                onclick={handleGenerateBackground}
            />

            <input
                class="uk-button uk-button-default"
                id="clear-button"
                type="button"
                value="Clear"
                onclick={handleClear}
            />

            <input
                class="uk-button uk-button-default"
                id="use-as-new-button"
                type="button"
                value="Use as New"
                onclick={handleUseAsNew}
            />

            <input
                class="uk-button uk-button-primary"
                id="save-button"
                type="button"
                value="Save Report"
                disabled={!befundtext.trim() || activeBefundtextID !== CUSTOM_BEFUNDTEXT_ID}
                onclick={handleSave}
            />

            <input
                class="uk-button uk-button-default"
                id="token-count-button"
                type="button"
                value="Count Tokens"
                disabled={!befundtext.trim() || !getSelectedModel() || tokenCountLoading}
                onclick={handleTokenCount}
            />
        </div>

        <div class="uk-margin">
            <div id="loading-spinner" class="uk-flex uk-flex-middle" hidden style="gap: 8px;">
                <span uk-spinner="ratio: 0.8"></span>
                <span>Generating...</span>
            </div>

            {#if tokenCountLoading}
                <div class="uk-flex uk-flex-middle uk-text-muted" style="gap: 8px;">
                    <span uk-spinner="ratio: 0.6"></span>
                    <span>Calculating tokens...</span>
                </div>
            {/if}

            {#if tokenCount !== null}
                <div class="uk-alert uk-alert-primary uk-margin-remove-bottom">
                    <strong>Token count:</strong>
                    {tokenCount.toLocaleString()} tokens
                </div>
            {/if}

            {#if tokenCountError}
                <div class="uk-alert uk-alert-danger uk-margin-remove-bottom">
                    <strong>Error:</strong>
                    {tokenCountError}
                </div>
            {/if}
        </div>
    </TextSelector>
</div>

<SaveModal
    isOpen={showSaveModal}
    text={befundtext}
    onClose={() => (showSaveModal = false)}
    onSave={handleSaveComplete}
/>

<style>
    :global(mark) {
        background-color: yellow;
    }
</style>
