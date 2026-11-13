/**
 * What is under a point of the screen, said by the names the page gives it.
 *
 * Plain DOM, nothing of Odoo imported: it reads the names Odoo writes in its
 * pages (a field's `name`, a column's `data-name`, a menu's
 * `data-menu-xmlid`) and the names a suite gives its own zones
 * (`data-remark`). A label is what the person reads next to the thing:
 * never a value shown in it.
 *
 * A field or a button the page gives no name is still said, by its label:
 * then its `name` is null, which tells the keeper where a screen could be
 * marked.
 */

// The module's own elements: never pointed at.
export const OWN = ".o_screen_remark";

const SCREEN = ".o_dialog, .o_action, .o_action_manager";

const BARE_BUTTON = "button, a[role=button], [role=button]";

// In order: a zone the suite named wins over what Odoo names; a name wins over a bare control.
const RULES = [
    { element: "zone", selector: "[data-remark]" },
    { element: "column", selector: "th[data-name]" },
    { element: "column", selector: ".o_list_renderer td[name]" },
    { element: "field", selector: ".o_field_widget[name]" },
    { element: "button", selector: "button[name]", within: ".o_view_controller, .o_dialog, .o_action" },
    { element: "menu", selector: "[data-menu-xmlid]" },
    { element: "bare", selector: `${BARE_BUTTON}, input, select, textarea, [data-label]` },
    { element: "screen", selector: SCREEN },
];

const MAX_LABEL = 120;
// What may be the label of a control drawn without one: label-like elements only, never a cell or a value.
const LABEL_LIKE = "label, th, legend, dt, .o_form_label, [class*='label'], [class*='caption']";
const MAX_LABEL_TEXT = 40; // a label is short; a longer text is a sentence or a value
const LEFT_REACH = 160; // pixels, from the label's right edge to the control
const ABOVE_REACH = 40; // pixels, from the label's bottom edge to the control

function clean(text) {
    const said = (text || "").replace(/\s+/g, " ").trim();
    return said ? said.slice(0, MAX_LABEL) : null;
}

/** The names of the fields this element sits in, outermost first: `line_ids` for a cell of a list in a form. */
function fieldsAround(el) {
    const names = [];
    let at = el.parentElement?.closest(".o_field_widget[name]");
    while (at) {
        names.unshift(at.getAttribute("name"));
        at = at.parentElement?.closest(".o_field_widget[name]");
    }
    return names;
}

function pathOf(el, name) {
    return [...fieldsAround(el), name].join(".");
}

/** The text a person reads for a label element, without what a widget adds (tooltips, marks). */
function textOf(el) {
    if (!el) {
        return null;
    }
    const copy = el.cloneNode(true);
    // a label may wrap its control: its options and its value are not the label
    copy.querySelectorAll("sup, .o_field_tooltip, .fa, .oi, select, option, input, textarea, button").forEach((n) =>
        n.remove()
    );
    return clean(copy.textContent);
}

function labelFor(id) {
    if (!id) {
        return null;
    }
    return textOf(document.querySelector(`label[for="${CSS.escape(id)}"]`));
}

function fieldLabel(el) {
    const withId = el.id ? el : el.querySelector("[id]");
    const found = labelFor(withId?.id);
    if (found) {
        return found;
    }
    // a label in the same row of a form, when it points nowhere
    const row = el.closest(".o_wrap_field, .o_inner_group > div, tr");
    return textOf(row?.querySelector(".o_form_label, .o_wrap_label label"));
}

function columnLabel(el) {
    const name = el.getAttribute("data-name") || el.getAttribute("name");
    const table = el.closest("table");
    const header = table?.querySelector(`thead th[data-name="${CSS.escape(name)}"]`);
    return textOf(header?.querySelector(".o_column_title, span") || header) || textOf(el.tagName === "TH" ? el : null);
}

function buttonLabel(el) {
    const stat = el.querySelector(".o_stat_text");
    if (stat) {
        return textOf(stat); // never .o_stat_value: it is a count, a value
    }
    return textOf(el) || clean(el.getAttribute("title") || el.getAttribute("aria-label") || el.dataset.tooltip);
}

/** Where the text of an element is drawn: a label box may be wider than its words (right-aligned labels). */
function textBox(el) {
    const range = document.createRange();
    range.selectNodeContents(el);
    const r = range.getBoundingClientRect();
    return r.width && r.height ? r : el.getBoundingClientRect();
}

/**
 * The label a person reads next to a control the page did not tie it to
 * (a screen drawn in absolute positions): the nearest label-like text on
 * its left on the same line, else the one just above it.
 */
export function nearbyLabel(el) {
    const box = el.getBoundingClientRect();
    const scope = el.closest(".o_dialog, .o_action, .o_action_manager") || document.body;
    let best = null;
    let nearest = Infinity;
    for (const candidate of scope.querySelectorAll(LABEL_LIKE)) {
        if (candidate.contains(el) || el.contains(candidate) || candidate.closest(OWN)) {
            continue;
        }
        if (candidate.querySelector("input, select, textarea, button")) {
            continue;
        }
        const r = textBox(candidate);
        if (!r || !r.width || !r.height) {
            continue;
        }
        let distance = Infinity;
        const sameLine = Math.min(r.bottom, box.bottom) - Math.max(r.top, box.top) > Math.min(r.height, box.height) / 2;
        if (sameLine && r.right <= box.left + 4 && box.left - r.right <= LEFT_REACH) {
            distance = box.left - r.right;
        }
        const aligned = Math.min(r.right, box.right) - Math.max(r.left, box.left) > 0 || Math.abs(r.left - box.left) < 24;
        if (aligned && r.bottom <= box.top + 4 && box.top - r.bottom <= ABOVE_REACH) {
            // a label above serves only when none stands on the left, on the same line
            distance = Math.min(distance, LEFT_REACH + box.top - r.bottom);
        }
        if (distance < nearest) {
            const text = textOf(candidate);
            if (text && text.length <= MAX_LABEL_TEXT) {
                best = text;
                nearest = distance;
            }
        }
    }
    return best;
}

function controlLabel(el) {
    if (el.dataset.label) {
        return clean(el.dataset.label);
    }
    if (["INPUT", "SELECT", "TEXTAREA"].includes(el.tagName)) {
        const found =
            clean(el.getAttribute("aria-label")) ||
            labelFor(el.id) ||
            textOf(el.closest("label")) ||
            nearbyLabel(el) ||
            clean(el.getAttribute("placeholder"));
        return found;
    }
    return buttonLabel(el) || nearbyLabel(el);
}

function zoneLabel(el) {
    return clean(el.dataset.remarkLabel) || textOf(el.querySelector("h1, h2, h3, h4, h5, h6")) || null;
}

/** What the rule found, said: its kind, its name, its label. */
function said(rule, el) {
    switch (rule.element) {
        case "zone":
            return { name: el.dataset.remark, label: zoneLabel(el) || el.dataset.remark };
        case "column": {
            const name = el.getAttribute("data-name") || el.getAttribute("name");
            return { name: pathOf(el, name), label: columnLabel(el) };
        }
        case "field": {
            const name = el.getAttribute("name");
            return { name: pathOf(el, name), label: fieldLabel(el) };
        }
        case "button":
            return { name: el.getAttribute("name"), label: buttonLabel(el) };
        case "menu":
            return { name: el.dataset.menuXmlid, label: textOf(el) };
        case "bare":
            // found by its label only: a button or a field, without a name
            return { element: el.matches(BARE_BUTTON) ? "button" : "field", name: null, label: controlLabel(el) };
        default:
            return { name: null, label: null };
    }
}

/** The dialog an element is in: the title a person reads at its top. */
export function dialogOf(el) {
    return textOf(el?.closest(".o_dialog")?.querySelector(".modal-title"));
}

/**
 * The zone under (x, y): `{el, element, name, label}`, or null.
 *
 * Looks through what is stacked above the content (an overlay, a
 * transparent layer); stops on the module's own elements.
 */
export function zoneAt(x, y) {
    for (const under of document.elementsFromPoint(x, y)) {
        if (under.closest(OWN)) {
            return null;
        }
        for (const rule of RULES) {
            const el = under.closest(rule.selector);
            if (!el || (rule.within && !el.closest(rule.within))) {
                continue;
            }
            return { el, element: rule.element, ...said(rule, el) };
        }
    }
    return null;
}
