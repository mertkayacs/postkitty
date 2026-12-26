// Run the real board script with a fake DOM and clipboard. No OS clipboard
// or network is accessed, and both click actions use the production handler.
const fs = require("node:fs");
const vm = require("node:vm");
const [source, clipboard, result, action] = process.argv.slice(2);
const messages = [], status = [], children = [];
let click, nativeCalls = 0, fallbackCalls = 0;
const text = "synthetic clipboard text";
const document = {
    createElement(tag) {
        const element = {
            tag, style: {}, classList: { add() {}, remove() {} },
            setAttribute() {}, select() {},
        };
        Object.defineProperty(element, "textContent", {
            set(value) { messages.push(value); },
        });
        return element;
    },
    body: {
        appendChild(element) { children.push(element); },
        removeChild(element) { children.splice(children.indexOf(element), 1); },
        addEventListener(event, handler) { if (event === "click") click = handler; },
    },
    execCommand(command) {
        if (command !== "copy" || !children.some(el => el.tag === "textarea" && el.value === text)) {
            throw new Error("unexpected fallback");
        }
        fallbackCalls++;
        if (result === "throw") throw new Error("copy not allowed");
        return result === "true";
    },
};
const navigator = clipboard === "absent" ? {} : {
    clipboard: {
        writeText(value) {
            if (value !== text) throw new Error("unexpected clipboard text");
            nativeCalls++;
            return clipboard === "resolve" ? Promise.resolve() : Promise.reject(new Error("copy not allowed"));
        },
    },
};
const hermesStatus = {};
Object.defineProperty(hermesStatus, "textContent", { set(value) { status.push(value); } });
const button = {
    getAttribute: () => text,
    closest: () => ({ querySelector: () => hermesStatus }),
};
const selector = action === "copy" ? "[data-copy-text]" : "[data-hermes-send]";
vm.runInNewContext(fs.readFileSync(source, "utf8"), {
    document, navigator, window: {}, setTimeout() {}, clearTimeout() {},
});
click({ target: { closest: current => current === selector ? button : null }, preventDefault() {} });
setImmediate(() => console.log(JSON.stringify({
    messages, status, nativeCalls, fallbackCalls,
    textareas: children.filter(element => element.tag === "textarea").length,
})));
