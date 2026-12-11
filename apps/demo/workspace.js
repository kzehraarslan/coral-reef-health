() => {
    const shell = document.getElementById("workspace-shell");
    if (!shell || shell.dataset.aquaenhanceDragBound === "true") {
        return;
    }
    shell.dataset.aquaenhanceDragBound = "true";

    const sourceZone = (event) => {
        const zone = event.target?.closest?.("#source-preview");
        return zone && shell.contains(zone) ? zone : null;
    };
    const clearDragFeedback = () => {
        const zone = shell.querySelector("#source-preview");
        if (zone) {
            delete zone.dataset.dragging;
        }
    };
    const showFileDrag = (event) => {
        if (!Array.from(event.dataTransfer?.types ?? []).includes("Files")) {
            return;
        }
        const zone = sourceZone(event);
        if (zone) {
            zone.dataset.dragging = "true";
        }
    };

    const syncImageRatio = (image) => {
        if (image?.tagName !== "IMG" || !sourceZone({ target: image })) {
            return;
        }
        const width = image.naturalWidth;
        const height = image.naturalHeight;
        if (!Number.isFinite(width) || !Number.isFinite(height) || width <= 0 || height <= 0) {
            return;
        }
        const ratio = width / height;
        if (Number.isFinite(ratio) && ratio > 0) {
            shell.style.setProperty("--image-ratio", String(ratio));
        }
    };
    // Display geometry only; the processing pipeline preserves source dimensions.
    shell.addEventListener("load", (event) => syncImageRatio(event.target), true);
    syncImageRatio(shell.querySelector("#source-preview")?.querySelector("img"));

    // Only visual feedback; Gradio retains native file-drop and upload ownership.
    shell.addEventListener("dragenter", showFileDrag, true);
    shell.addEventListener("dragover", showFileDrag, true);
    shell.addEventListener("dragleave", (event) => {
        const zone = sourceZone(event);
        if (zone && !zone.contains(event.relatedTarget)) {
            delete zone.dataset.dragging;
        }
    }, true);
    shell.addEventListener("drop", clearDragFeedback, true);
    shell.addEventListener("dragend", clearDragFeedback, true);
    window.addEventListener("blur", clearDragFeedback);
}
