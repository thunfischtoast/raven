<script lang="ts">
    import GenerationsList from "./GenerationsList.svelte";
    import Input from "./Input.svelte";
    import Output from "./Output.svelte";

    let leftWidth = $state(50); // Prozent
    let isResizing = $state(false);
    let startX = $state(0);
    let startLeftWidth = $state(0);

    function handleMouseDown(e: MouseEvent) {
        isResizing = true;
        startX = e.clientX;
        startLeftWidth = leftWidth;
        document.addEventListener("mousemove", handleMouseMove);
        document.addEventListener("mouseup", handleMouseUp);
        e.preventDefault();
    }

    function handleMouseMove(e: MouseEvent) {
        if (!isResizing) return;

        const container = document.querySelector(".resizable-container") as HTMLElement;
        if (!container) return;

        const containerWidth = container.offsetWidth;
        const deltaX = e.clientX - startX;
        const deltaPercent = (deltaX / containerWidth) * 100;

        let newLeftWidth = startLeftWidth + deltaPercent;

        // Mindest- und Maximalbreiten
        newLeftWidth = Math.max(20, Math.min(80, newLeftWidth));

        leftWidth = newLeftWidth;
    }

    function handleMouseUp() {
        isResizing = false;
        document.removeEventListener("mousemove", handleMouseMove);
        document.removeEventListener("mouseup", handleMouseUp);
    }
</script>

<div class="resizable-container uk-margin-small-left uk-margin-small-right">
    <!-- Left Column -->
    <div class="left-panel uk-card uk-card-default uk-card-body" style="width: {leftWidth}%">
        <h3 class="uk-card-title">Input</h3>
        <Input />
    </div>

    <!-- Resizer -->
    <div class="resizer" onmousedown={handleMouseDown}></div>

    <!-- Right Column -->
    <div class="right-panel uk-card uk-card-default uk-card-body" style="width: {100 - leftWidth}%">
        <Output />
    </div>
</div>

<div class="uk-card uk-card-default uk-card-body uk-margin-small-left uk-margin-small-right">
    <GenerationsList />
</div>

<style>
    .resizable-container {
        display: flex;
        height: auto;
        min-height: 600px;
        gap: 0;
    }

    .left-panel,
    .right-panel {
        overflow: auto;
        min-width: 200px;
        background: var(--background-white);
    }

    .resizer {
        width: 6px;
        background: linear-gradient(
            to right,
            var(--border-color),
            var(--secondary-color),
            var(--border-color)
        );
        cursor: col-resize;
        flex-shrink: 0;
        transition: all 0.2s ease;
        position: relative;
    }

    .resizer::before {
        content: "";
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        width: 2px;
        height: 40px;
        background: var(--border-color);
        border-radius: 1px;
    }

    .resizer:hover {
        background: linear-gradient(
            to right,
            var(--primary-color),
            var(--primary-hover),
            var(--primary-color)
        );
        transform: scaleX(1.2);
    }

    .resizer:hover::before {
        background: white;
    }

    .resizer:active {
        background: var(--primary-color);
    }

    :global(body.resizing) {
        cursor: col-resize !important;
        user-select: none;
    }
</style>
