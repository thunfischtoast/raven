<script lang="ts">
    import type { Snippet } from "svelte";
    import { getDenyPopupVisible } from "../stores/ratingsStore.svelte";

    interface Props {
        children?: Snippet;
    }
    let { children }: Props = $props();

    let selectedText = $state("");
    let selectionPosition = $state({ x: 0, y: 0 });
    let showCopyIcon = $state(false);

    function handleSelection() {
        const selection = window.getSelection();
        if (selection && selection.toString().trim() && getDenyPopupVisible()) {
            selectedText = selection.toString();
            const range = selection.getRangeAt(0);
            const rect = range.getBoundingClientRect();
            selectionPosition = {
                x: rect.right + window.scrollX,
                y: rect.top + window.scrollY,
            };
            showCopyIcon = true;
        } else {
            showCopyIcon = false;
        }
    }

    function copyToCorrectAnswer() {
        const textArea = document.querySelector(".correct-answer") as HTMLTextAreaElement;
        if (textArea) {
            textArea.value = selectedText;
            // Trigger change event
            const event = new Event("input", { bubbles: true });
            textArea.dispatchEvent(event);
        } else {
            // check for source field
            const sourceArea = document.querySelector(".correct-source") as HTMLTextAreaElement;
            if (sourceArea) {
                sourceArea.value = selectedText;
                // Trigger change event
                const event = new Event("input", { bubbles: true });
                sourceArea.dispatchEvent(event);
            }
        }
        showCopyIcon = false;
    }
</script>

<div onmouseup={handleSelection}>
    {#if children}
        {@render children()}
    {/if}
</div>

{#if showCopyIcon}
    <div
        style="position: absolute; left: {selectionPosition.x - 100}px; top: {selectionPosition.y -
            70}px; cursor: pointer; background: white; padding: 4px; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.2);"
        onclick={copyToCorrectAnswer}
    >
        📋
    </div>
{/if}
