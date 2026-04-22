<script lang="ts">
    import { setDenyPopupVisible } from "./stores/ratingsStore.svelte";
    import { getActiveBefundtextId } from "./stores/reportStore.svelte";
    import { getCurrentGeneration } from "./stores/generationStore.svelte";

    import { API_BASE_URL } from "./config";

    interface Props {
        key: string;
        value: string;
        ratingId: number;
        showDenyPopup: boolean;
        addRatingItem: (
            isAccepted: boolean,
            deny_reason: string,
            comments: string,
            correct_answer: string,
            correct_source: string,
            source?: string,
        ) => void;
        reportId: number;
        templateId: number;
        templateSchema?: any;
    }
    let {
        key,
        value,
        ratingId,
        showDenyPopup = $bindable(),
        addRatingItem,
        templateSchema = null,
    }: Props = $props();

    const DENY_REASONS = [
        { value: "erroneous", label: "Erroneous" },
        { value: "missing", label: "Missing" },
        { value: "incomplete", label: "Incomplete" },
        { value: "too_much", label: "Overabundant" },
        { value: "incorrect_summary", label: "Incorrect Summary" },
        { value: "incorrect_field", label: "Incorrect field" },
        { value: "answer_correct_wrong_source", label: "Answer correct, but wrong source" },
        { value: "syntax_error", label: "Syntax error (e.g. spelling)" },
        { value: "non_requested_field", label: "Field was not requested" },
        { value: "unsupported", label: "Not supported by source" },
        { value: "other", label: "Other" },
    ] as const;

    let containerRef: HTMLDivElement;

    $effect(() => {
        setDenyPopupVisible(showDenyPopup);
    });

    $effect(() => {
        if (showDenyPopup && containerRef) {
            containerRef.focus();
        }
    });

    let activeBefundtextID = $derived(getActiveBefundtextId());
    let currentGeneration = $derived(getCurrentGeneration());

    // Extract enum values for the current key
    let enumValues = $derived.by(() => {
        if (!templateSchema?.properties?.[key]) {
            return null;
        }

        const property = templateSchema.properties[key];

        // Check for direct enum
        if (property.enum) {
            return property.enum;
        }

        // Check for enum in anyOf array
        if (property.anyOf && Array.isArray(property.anyOf)) {
            for (const option of property.anyOf) {
                if (option.enum) {
                    return option.enum;
                }
            }
        }

        return null;
    });

    // Check if the field is a boolean type
    let isBooleanField = $derived.by(() => {
        if (!templateSchema?.properties?.[key]) {
            return false;
        }

        const property = templateSchema.properties[key];

        // Check for direct boolean type
        if (property.type === "boolean") {
            return true;
        }

        // Check for boolean in anyOf array
        if (property.anyOf && Array.isArray(property.anyOf)) {
            for (const option of property.anyOf) {
                if (option.type === "boolean") {
                    return true;
                }
            }
        }

        return false;
    });

    // Check if the field has a corresponding source field
    let hasSourceField = $derived.by(() => {
        if (!templateSchema?.properties) {
            return false;
        }

        const sourceKey = `${key}__source`;
        return templateSchema.properties.hasOwnProperty(sourceKey);
    });

    let denyReason = $state("");
    let comments = $state("");
    let correctAnswer = $state("");
    let correctSource = $state("");
    let suggestedAnswers = $state<any[]>([]);
    let showSuggestions = $state(false);
    let loadingSuggestions = $state(false);
    let suggestionsError = $state<string | null>(null);

    // Enhanced keyboard handler
    function handleKeydown(event: KeyboardEvent) {
        const key = event.key.toLowerCase();

        // Number keys 1-8
        if (key >= "1" && key <= "9") {
            const index = parseInt(key) - 1;
            if (index < DENY_REASONS.length) {
                denyReason = DENY_REASONS[index].value;
                event.preventDefault();
            }
        }

        if (key == "0") {
            const index = 9;
            denyReason = DENY_REASONS[index].value;
            event.preventDefault();
        }

        // ESC to cancel
        if (key === "escape") {
            cancel();
            event.preventDefault();
        }

        // Enter to confirm (if reason is selected)
        if (key === "enter" && denyReason) {
            confirm();
            event.preventDefault();
        }
    }

    function cancel() {
        showDenyPopup = false;
    }

    function confirm() {
        if (!denyReason) {
            alert("Bitte wählen Sie einen Grund aus");
            return;
        }

        // Get the source value from the current generation's result_parsed
        let sourceValue = null;
        if (currentGeneration?.result_parsed) {
            try {
                const responseData =
                    typeof currentGeneration.result_parsed === "string"
                        ? JSON.parse(currentGeneration.result_parsed)
                        : currentGeneration.result_parsed;

                if (
                    responseData[key] &&
                    typeof responseData[key] === "object" &&
                    responseData[key].source !== undefined
                ) {
                    sourceValue = responseData[key].source;
                }
            } catch (e) {
                console.error("Error parsing response data for source:", e);
            }
        }

        // For fields with source, pass the correct source as well
        if (hasSourceField) {
            addRatingItem(false, denyReason, comments, correctAnswer, correctSource, sourceValue);
        } else {
            addRatingItem(false, denyReason, comments, correctAnswer, "", sourceValue);
        }
        showDenyPopup = false;
    }

    async function suggestAnswers() {
        loadingSuggestions = true;
        suggestionsError = null;

        try {
            const response = await fetch(
                `${API_BASE_URL}/ratings/correct-answers/${activeBefundtextID}/${currentGeneration?.template_id}/${key}`,
            );
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            suggestedAnswers = data.correct_answers;
            showSuggestions = true;

            if (suggestedAnswers.length === 0) {
                suggestionsError = "Keine Vorschläge für diesen Schlüssel gefunden";
            }
        } catch (e) {
            suggestionsError = e instanceof Error ? e.message : "Fehler beim Laden der Vorschläge";
            console.error("Error loading suggested answers:", e);
        } finally {
            loadingSuggestions = false;
        }
    }

    function selectSuggestedAnswer(answer: string) {
        correctAnswer = answer;
        showSuggestions = false;

        // Get the source value from the current generation's result_parsed
        let sourceValue = null;
        if (currentGeneration?.result_parsed) {
            try {
                const responseData =
                    typeof currentGeneration.result_parsed === "string"
                        ? JSON.parse(currentGeneration.result_parsed)
                        : currentGeneration.result_parsed;

                if (
                    responseData[key] &&
                    typeof responseData[key] === "object" &&
                    responseData[key].source !== undefined
                ) {
                    sourceValue = responseData[key].source;
                }
            } catch (e) {
                console.error("Error parsing response data for source:", e);
            }
        }

        // For fields with source, we might want to auto-fill the source too
        // but for now just confirm with the answer
        if (hasSourceField) {
            addRatingItem(
                false,
                denyReason || "erroneous",
                comments,
                correctAnswer,
                correctSource,
                sourceValue,
            );
        } else {
            addRatingItem(
                false,
                denyReason || "erroneous",
                comments,
                correctAnswer,
                "",
                sourceValue,
            );
        }
        showDenyPopup = false;
    }
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<div
    bind:this={containerRef}
    onkeydown={handleKeydown}
    tabindex="0"
    role="dialog"
    aria-label="Deny reason selection"
>
    <div class="keyboard-hints">
        <small>
            Tastenkürzel: <kbd>1-8</kbd> für Grund, <kbd>Enter</kbd> bestätigen, <kbd>Esc</kbd> abbrechen
        </small>
    </div>

    <div class="reason-grid">
        {#each DENY_REASONS as option, index}
            <button
                class="reason-option {denyReason === option.value ? 'selected' : ''}"
                onclick={() => (denyReason = option.value)}
            >
                <span class="shortcut">{index + 1}</span>
                <span class="label">{option.label}</span>
            </button>
        {/each}
    </div>
    <textarea
        class="comments"
        placeholder="Zusätzliche Kommentare (optional)"
        rows="3"
        bind:value={comments}
    ></textarea>
    {#if enumValues}
        <div class="correct-answer-field">
            <label for="correct-answer-select">Richtige Antwort (optional):</label>
            <select id="correct-answer-select" class="uk-select" bind:value={correctAnswer}>
                <option value="">-- Bitte wählen --</option>
                {#each enumValues as enumValue}
                    <option value={enumValue}>{enumValue}</option>
                {/each}
            </select>
        </div>
    {:else if isBooleanField}
        <div class="correct-answer-field">
            <label>Correct answer (optional):</label>
            <div class="boolean-radio-group">
                <label class="radio-option">
                    <input type="radio" bind:group={correctAnswer} value="" />
                    <span>N/A</span>
                </label>
                <label class="radio-option">
                    <input type="radio" bind:group={correctAnswer} value="true" />
                    <span>True</span>
                </label>
                <label class="radio-option">
                    <input type="radio" bind:group={correctAnswer} value="false" />
                    <span>False</span>
                </label>
            </div>
        </div>
    {:else}
        <textarea
            class="correct-answer"
            placeholder="Correct answer (optional)"
            rows="3"
            bind:value={correctAnswer}
        ></textarea>
    {/if}

    {#if hasSourceField}
        <div class="correct-source-field">
            <label for="correct-source">Correct source (optional):</label>
            <textarea
                id="correct-source"
                class="correct-source"
                placeholder="Source text that supports the correct answer"
                rows="3"
                bind:value={correctSource}
            ></textarea>
        </div>
    {/if}

    {#if showSuggestions}
        <div class="suggestions-container">
            <h4>Vorgeschlagene Antworten:</h4>
            {#if suggestedAnswers.length > 0}
                <table class="uk-table uk-table-small uk-table-striped">
                    <thead>
                        <tr>
                            <th>Antwort</th>
                            <th>Quelle</th>
                            <th>Kommentare</th>
                            <th>Aktion</th>
                        </tr>
                    </thead>
                    <tbody>
                        {#each suggestedAnswers as answer}
                            <tr>
                                <td>{answer.value}</td>
                                <td>
                                    {answer.source_type === "accepted_value"
                                        ? "Akzeptiert"
                                        : "Korrektur"}
                                    (Rating {answer.rating_id})
                                </td>
                                <td>{answer.comments || "-"}</td>
                                <td>
                                    <button
                                        class="uk-button uk-button-small uk-button-primary"
                                        onclick={() => selectSuggestedAnswer(answer.value)}
                                    >
                                        Auswählen
                                    </button>
                                </td>
                            </tr>
                        {/each}
                    </tbody>
                </table>
            {:else}
                <p>Keine Vorschläge verfügbar</p>
            {/if}
            <button
                class="uk-button uk-button-small uk-button-default"
                onclick={() => (showSuggestions = false)}
            >
                Vorschläge schließen
            </button>
        </div>
    {/if}

    {#if suggestionsError}
        <div class="uk-alert uk-alert-warning">
            {suggestionsError}
        </div>
    {/if}

    <div class="action-buttons">
        <div class="primary-actions">
            <button class="uk-button uk-button-primary" onclick={confirm} disabled={!denyReason}>
                <span uk-icon="check"></span>
                Bestätigen
            </button>
            <button class="uk-button uk-button-default" onclick={cancel}>
                <span uk-icon="close"></span>
                Abbrechen
            </button>
        </div>
        <button
            class="uk-button uk-button-secondary suggest-btn"
            onclick={suggestAnswers}
            disabled={loadingSuggestions}
        >
            <span uk-icon="lightbulb"></span>
            {loadingSuggestions ? "Lädt..." : "Vorschläge"}
        </button>
    </div>
</div>

<style>
    .keyboard-hints {
        margin-bottom: 16px;
        text-align: center;
        color: #666;
    }

    .keyboard-hints kbd {
        background: #f5f5f5;
        border: 1px solid #ccc;
        border-radius: 3px;
        padding: 2px 4px;
        font-size: 11px;
        font-family: monospace;
    }

    .reason-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 8px;
        margin-bottom: 16px;
    }

    .reason-option {
        display: flex;
        align-items: center;
        padding: 12px;
        border: 2px solid #e5e5e5;
        border-radius: 6px;
        background: white;
        cursor: pointer;
        transition: all 0.2s ease;
        text-align: left;
    }

    .reason-option:hover {
        border-color: #0f6ecd;
        background: #f8fafc;
    }

    .reason-option.selected {
        border-color: #0f6ecd;
        background: #e6f3ff;
    }

    .shortcut {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 20px;
        background: #666;
        color: white;
        border-radius: 50%;
        font-size: 12px;
        font-weight: bold;
        margin-right: 8px;
        flex-shrink: 0;
    }

    .reason-option.selected .shortcut {
        background: #0f6ecd;
    }

    .label {
        flex: 1;
    }

    .suggestions-container {
        margin: 10px 0;
        padding: 10px;
        border: 1px solid #e5e5e5;
        border-radius: 4px;
        background-color: #f8f8f8;
    }

    .action-buttons {
        margin-top: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
    }

    .primary-actions {
        display: flex;
        gap: 8px;
    }

    .suggest-btn {
        margin-left: auto;
    }

    .correct-answer-field {
        margin-bottom: 16px;
    }

    .correct-answer-field label {
        display: block;
        margin-bottom: 4px;
        font-weight: bold;
        font-size: 14px;
    }

    .correct-source-field {
        margin-bottom: 16px;
    }

    .correct-source-field label {
        display: block;
        margin-bottom: 4px;
        font-weight: bold;
        font-size: 14px;
    }

    .correct-source {
        width: 100%;
        padding: 8px;
        border: 1px solid #ccc;
        border-radius: 4px;
        font-family: inherit;
        resize: vertical;
    }

    .boolean-radio-group {
        display: flex;
        gap: 16px;
        margin-top: 8px;
    }

    .radio-option {
        display: flex;
        align-items: center;
        gap: 6px;
        cursor: pointer;
        font-weight: normal;
    }

    .radio-option input[type="radio"] {
        margin: 0;
    }

    .radio-option span {
        user-select: none;
    }

    div:focus {
        outline: none;
    }
</style>
