"use strict";

const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const source = readFileSync(
    join(__dirname, "../apps/demo/workspace.js"),
    "utf8",
);

class ElementStub {
    constructor(id, parent = null, tagName = "DIV") {
        this.id = id;
        this.tagName = tagName;
        this.styleValues = new Map();
        this.style = {
            setProperty: (name, value) => this.styleValues.set(name, value),
            getPropertyValue: (name) => this.styleValues.get(name) ?? "",
        };
        this.parent = parent;
        this.children = [];
        this.dataset = {};
        this.listeners = new Map();
        this.listenerOptions = new Map();
        if (parent) parent.children.push(this);
    }

    contains(node) {
        for (let current = node; current; current = current.parent) {
            if (current === this) return true;
        }
        return false;
    }

    closest(selector) {
        assert.equal(selector, "#source-preview");
        for (let current = this; current; current = current.parent) {
            if (current.id === "source-preview") return current;
        }
        return null;
    }

    querySelector(selector) {
        assert.ok(selector === "#source-preview" || selector === "img");
        const pending = [...this.children];
        while (pending.length) {
            const current = pending.shift();
            if (selector === "#source-preview" && current.id === "source-preview") return current;
            if (selector === "img" && current.tagName === "IMG") return current;
            pending.push(...current.children);
        }
        return null;
    }

    addEventListener(type, listener, options) {
        const listeners = this.listeners.get(type) ?? [];
        listeners.push(listener);
        this.listeners.set(type, listeners);
        const registeredOptions = this.listenerOptions.get(type) ?? [];
        registeredOptions.push(options);
        this.listenerOptions.set(type, registeredOptions);
    }

    dispatch(type, target = this, types = ["Files"], relatedTarget = null) {
        const event = {
            target,
            relatedTarget,
            dataTransfer: { types },
            preventDefault() {
                assert.fail("Visual feedback must not prevent native upload behavior.");
            },
            stopPropagation() {
                assert.fail("Visual feedback must not intercept native upload events.");
            },
        };
        for (const listener of this.listeners.get(type) ?? []) listener(event);
    }
}

function fixture(existingDimensions = null) {
    const shell = new ElementStub("workspace-shell");
    const zone = new ElementStub("source-preview", shell);
    const child = new ElementStub("native-upload-child", zone);
    const outside = new ElementStub("workspace-controls", shell);
    const window = new ElementStub("window");
    if (existingDimensions) {
        const image = new ElementStub("existing-source-image", zone, "IMG");
        [image.naturalWidth, image.naturalHeight] = existingDimensions;
    }
    const initialize = vm.runInNewContext(source, {
        document: {
            getElementById(id) {
                assert.equal(id, "workspace-shell");
                return shell;
            },
        },
        window,
    });
    initialize();
    return { shell, zone, child, outside, window, initialize };
}

test("file drag highlights its source and clears after drop, dragend, or blur", () => {
    const { shell, zone, child, window } = fixture();
    shell.dispatch("dragenter", child);
    assert.equal(zone.dataset.dragging, "true");
    shell.dispatch("dragover", child);
    assert.equal(zone.dataset.dragging, "true");

    shell.dispatch("drop", child);
    assert.equal(zone.dataset.dragging, undefined);
    shell.dispatch("dragenter", child);
    window.dispatch("blur");
    assert.equal(zone.dataset.dragging, undefined);
    shell.dispatch("dragenter", child);
    shell.dispatch("dragend", child);
    assert.equal(zone.dataset.dragging, undefined);
});

test("moving between upload children retains feedback; leaving the zone clears it", () => {
    const { shell, zone, child, outside } = fixture();
    const secondChild = new ElementStub("native-upload-label", zone);
    shell.dispatch("dragenter", child);
    shell.dispatch("dragleave", child, ["Files"], secondChild);
    assert.equal(zone.dataset.dragging, "true");

    shell.dispatch("dragleave", secondChild, ["Files"], outside);
    assert.equal(zone.dataset.dragging, undefined);
    shell.dispatch("dragenter", child);
    shell.dispatch("dragleave", child, ["Files"], null);
    assert.equal(zone.dataset.dragging, undefined);
});

test("non-file drags are ignored and repeated initialization does not bind twice", () => {
    const { shell, zone, child, outside, window, initialize } = fixture();
    shell.dispatch("dragenter", child, ["text/plain"]);
    shell.dispatch("dragover", child, ["text/uri-list"]);
    shell.dispatch("dragenter", outside);
    assert.equal(zone.dataset.dragging, undefined);

    const before = [...shell.listeners].map(([type, listeners]) => [type, listeners.length]);
    initialize();
    assert.deepEqual(
        [...shell.listeners].map(([type, listeners]) => [type, listeners.length]),
        before,
    );
    for (const type of ["dragenter", "dragover", "dragleave", "drop", "dragend"]) {
        assert.deepEqual(shell.listenerOptions.get(type), [true]);
    }
    assert.equal(window.listeners.get("blur").length, 1);
    assert.deepEqual(window.listenerOptions.get("blur"), [undefined]);
    assert.equal(shell.dataset.aquaenhanceDragBound, "true");

    // Delegation follows the owned ID even when Gradio rebuilds its image subtree.
    shell.children.splice(shell.children.indexOf(zone), 1);
    const replacement = new ElementStub("source-preview", shell);
    const replacementChild = new ElementStub("new-native-upload-child", replacement);
    shell.dispatch("dragenter", replacementChild);
    assert.equal(replacement.dataset.dragging, "true");
    shell.dispatch("drop", replacementChild);
    assert.equal(replacement.dataset.dragging, undefined);
});

test("source image load sets square, landscape, and portrait display ratios only", () => {
    const { shell, zone } = fixture();
    for (const [width, height, ratio] of [[227, 227, "1"], [400, 200, "2"], [200, 400, "0.5"]]) {
        const image = new ElementStub("source-image", zone, "IMG");
        image.naturalWidth = width;
        image.naturalHeight = height;
        Object.defineProperty(image, "src", {
            get: () => "local-source.png",
            set: () => assert.fail("Display sizing must not replace the source."),
        });
        shell.dispatch("load", image);
        assert.equal(shell.style.getPropertyValue("--image-ratio"), ratio);
        assert.equal(image.naturalWidth, width);
        assert.equal(image.naturalHeight, height);
        assert.equal(image.src, "local-source.png");
        assert.equal(image.styleValues.size, 0);
    }
    assert.deepEqual([...shell.styleValues.keys()], ["--image-ratio"]);
});

test("initialization synchronizes an already loaded source image", () => {
    for (const [width, height, ratio] of [[227, 227, "1"], [400, 200, "2"], [200, 400, "0.5"]]) {
        const { shell } = fixture([width, height]);
        assert.equal(shell.style.getPropertyValue("--image-ratio"), ratio);
        assert.deepEqual(shell.listenerOptions.get("load"), [true]);
    }
});

test("result images, non-images, and unavailable or invalid source dimensions are ignored", () => {
    const { shell, zone, child, outside } = fixture([300, 200]);
    const resultZone = new ElementStub("result-preview", shell);
    const result = new ElementStub("result-image", resultZone, "IMG");
    result.naturalWidth = 200;
    result.naturalHeight = 400;
    shell.dispatch("load", result);
    child.naturalWidth = 200;
    child.naturalHeight = 400;
    shell.dispatch("load", child);
    const unrelated = new ElementStub("unrelated-image", outside, "IMG");
    unrelated.naturalWidth = 200;
    unrelated.naturalHeight = 400;
    shell.dispatch("load", unrelated);

    for (const dimensions of [
        [0, 227], [227, 0], [-1, 227], [227, -1],
        [NaN, 227], [227, NaN], [Infinity, 227], [227, Infinity],
        [-Infinity, 227], [227, -Infinity], ["227", 227], [227, undefined],
        [Number.MAX_VALUE, Number.MIN_VALUE], [Number.MIN_VALUE, Number.MAX_VALUE],
    ]) {
        const image = new ElementStub("invalid-source-image", zone, "IMG");
        [image.naturalWidth, image.naturalHeight] = dimensions;
        shell.dispatch("load", image);
        assert.equal(shell.style.getPropertyValue("--image-ratio"), "1.5");
    }
    assert.equal(shell.style.getPropertyValue("--image-ratio"), "1.5");
    assert.equal(result.styleValues.size, 0);
    assert.equal(zone.styleValues.size, 0);
});

test("ratio synchronization follows a rebuilt source subtree without duplicate listeners", () => {
    const { shell, zone, initialize } = fixture([227, 227]);
    shell.children.splice(shell.children.indexOf(zone), 1);
    const replacement = new ElementStub("source-preview", shell);
    const image = new ElementStub("replacement-source-image", replacement, "IMG");
    image.naturalWidth = 400;
    image.naturalHeight = 200;
    initialize();
    shell.dispatch("load", image);

    assert.equal(shell.style.getPropertyValue("--image-ratio"), "2");
    assert.equal(shell.listeners.get("load").length, 1);
    assert.deepEqual(shell.listenerOptions.get("load"), [true]);
});
