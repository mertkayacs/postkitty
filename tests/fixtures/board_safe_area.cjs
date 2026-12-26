// Exercise the script embedded in the generated board with two independent fake stages.
// The initial state comes from the actual rendered markup, not from assumed defaults.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const html = fs.readFileSync(process.argv[2], "utf8");
const toggles = [...html.matchAll(/<button\b([^>]*\bdata-toggle-safe-area\b[^>]*)>([^<]*)<\/button>/g)];
const overlays = [...html.matchAll(/<div class="(safe(?:\s[^"]*)?)"[^>]*>/g)];
assert.equal(toggles.length, 2);
assert.equal(overlays.length, toggles.length);

function classList(initial) {
    const classes = new Set(initial);
    return {
        contains: name => classes.has(name),
        toggle(name) {
            if (classes.delete(name)) return false;
            classes.add(name);
            return true;
        },
    };
}

const stages = toggles.map((match, index) => {
    const aria = /\baria-pressed="([^"]*)"/.exec(match[1]);
    const attributes = new Map(aria ? [["aria-pressed", aria[1]]] : []);
    const area = { classList: classList(overlays[index][1].split(/\s+/)) };
    const stage = { querySelector: selector => selector === ".safe" ? area : null };
    const button = {
        textContent: match[2],
        getAttribute: name => attributes.get(name) ?? null,
        setAttribute: (name, value) => attributes.set(name, String(value)),
        closest: selector => selector === ".stage" ? stage : null,
    };
    return { button, area };
});

let click;
const document = {
    createElement: () => ({ setAttribute() {} }),
    body: {
        appendChild() {},
        addEventListener(event, handler) { if (event === "click") click = handler; },
    },
};
const start = html.lastIndexOf("<script>");
const end = html.lastIndexOf("</script>");
assert(start >= 0 && end > start);
vm.runInNewContext(html.slice(start + "<script>".length, end), { document, navigator: {}, window: {} });
assert.equal(typeof click, "function");

const snapshot = () => stages.map(({ button, area }) => [
    button.getAttribute("aria-pressed"), button.textContent, area.classList.contains("show"),
]);
const states = [snapshot()];
for (const { button } of stages) {
    const event = { target: { closest: selector => selector === "[data-toggle-safe-area]" ? button : null } };
    click(event);
    states.push(snapshot());
    click(event);
    states.push(snapshot());
}
console.log(JSON.stringify(states));
