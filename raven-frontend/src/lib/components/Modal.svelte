<script lang="ts">
    import type { Snippet } from "svelte";

    interface Props {
        title: string;
        isOpen: boolean;
        onClose: () => void;
        onConfirm: () => void;
        confirmText?: string;
        cancelText?: string;
        confirmButtonClass?: string;
        children?: Snippet;
    }
    let {
        title,
        isOpen,
        onClose,
        onConfirm,
        confirmText = "Bestätigen",
        cancelText = "Abbrechen",
        confirmButtonClass = "uk-button-danger",
        children,
    }: Props = $props();

    const titleId = `modal-title-${crypto.randomUUID()}`;

    function onWindowKeydown(e: KeyboardEvent) {
        if (isOpen && e.key === "Escape") {
            e.stopPropagation();
            onClose();
        }
    }

    function onOverlayClick(e: MouseEvent) {
        // Only close when the click was on the overlay itself, not on content
        // inside the dialog that bubbled up.
        if (e.target === e.currentTarget) {
            onClose();
        }
    }
</script>

<svelte:window onkeydown={onWindowKeydown} />

{#if isOpen}
    <!--
        The overlay is purely decorative scaffolding for the click-outside-to-close
        affordance. role="presentation" opts it out of the accessibility tree so
        assistive tech sees the <dialog>-roled child, not this div.
    -->
    <div class="modal-overlay" role="presentation" onclick={onOverlayClick}>
        <div
            class="modal-content"
            role="dialog"
            aria-modal="true"
            aria-labelledby={titleId}
            tabindex="-1"
        >
            <div class="modal-header">
                <h2 id={titleId}>{title}</h2>
                <button class="close-button" type="button" aria-label="Close" onclick={onClose}
                    >&times;</button
                >
            </div>
            <div class="modal-body">
                {#if children}
                    {@render children()}
                {/if}
            </div>
            <div class="modal-footer">
                <button class="uk-button uk-button-default" type="button" onclick={onClose}>
                    {cancelText}
                </button>
                <button class="uk-button {confirmButtonClass}" type="button" onclick={onConfirm}>
                    {confirmText}
                </button>
            </div>
        </div>
    </div>
{/if}

<style>
    .modal-overlay {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.5);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 1000;
    }

    .modal-content {
        background: white;
        padding: 20px;
        border-radius: 4px;
        width: 90%;
        max-width: 500px;
        box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
    }

    .modal-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
    }

    .modal-header h2 {
        margin: 0;
    }

    .close-button {
        background: none;
        border: none;
        font-size: 24px;
        cursor: pointer;
        padding: 0;
        color: #666;
    }

    .close-button:hover {
        color: #000;
    }

    .modal-body {
        margin-bottom: 20px;
    }

    .modal-footer {
        display: flex;
        justify-content: flex-end;
        gap: 10px;
    }
</style>
