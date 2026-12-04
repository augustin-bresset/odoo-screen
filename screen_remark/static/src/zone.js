/**
 * What is under a point of the screen, said by the names the page gives it.
 *
 * Plain DOM, nothing of Odoo imported: it reads the names Odoo writes in its
 * pages (a field's `name`, a column's `data-name`, a menu's
 * `data-menu-xmlid`) and the names a suite gives its own zones
 * (`data-remark`). A label is what the person reads next to the thing:
 * never a value shown in it.
 *
 * The nearest thing wins: the button inside a zone is the button, and the
 * zone is kept as what is around it (`within`), with the tab and the list
 * it sits in. A label is its field. Where nothing is named, the part of the
 * screen is said (the search, a line of a list, a card) before the screen
 * itself.
 *
 * A field or a button the page gives no name is still said, by its label:
 * then its `name` is null, which tells the keeper where a screen could be
 * marked.
 */

// The module's own elements: never pointed at.
export const OWN = ".o_screen_remark";

const FIELD = ".o_field_widget[name]";
const CELL = "th[data-name], .o_list_renderer td[name]";
const BARE_BUTTON = "button, a[role=button], [role=button]";
export const BARE = `${BARE_BUTTON}, input, select, textarea, [data-label]`;
const INPUTS = "input, select, textarea";
const NAVBAR = ".o_main_navbar";
// The screens Odoo draws itself: there a label is tied to its field, never looked for beside it.
const STANDARD_VIEW = ".o_view_controller";

/**
 * The parts of a screen of Odoo that have no name of their own: said as a
 * zone named `web.<part>`. Their words are the module's (words.js), never
 * their text: a breadcrumb, the header of a group, a card hold values.
 * `whole`: nothing inside is said but the part itself.
 */
export const PARTS = [
    { name: "web.search", selector: ".o_searchview", whole: true },
    { name: "web.search_panel", selector: ".o_search_panel", whole: true },
    { name: "web.user_menu", selector: ".o_user_menu", whole: true },
    { name: "web.company", selector: ".o_switch_company_menu", whole: true },
    // of the module mail, read in its source: no screen of the tests has it
    { name: "web.chatter", selector: ".o-mail-Chatter", whole: true },
    { name: "web.pager", selector: ".o_pager" },
    { name: "web.breadcrumb", selector: ".o_breadcrumb" },
    { name: "web.row", selector: "tr.o_data_row" },
    { name: "web.group", selector: "tr.o_group_header" },
    { name: "web.totals", selector: ".o_list_renderer tfoot" },
    { name: "web.card", selector: ".o_kanban_record:not(.o_kanban_ghost)" },
    { name: "web.kanban_column", selector: ".o_kanban_header" },
    { name: "web.navbar", selector: NAVBAR },
];
const WHOLE = PARTS.filter((part) => part.whole)
    .map((part) => part.selector)
    .join(", ");
// The parts that say something more about a field, a button or a column found inside them.
const PARTS_AROUND = ["web.card", "web.navbar", "web.pager"];
const SAID_WITH_PART = ["field", "button", "column"];
export const SECTION = ".o_horizontal_separator"; // the title of a group of a form: written in the view, never a value

const MAX_LABEL = 120;
// What may be the label of a control drawn without one: label-like elements only, never a cell or a value.
const LABEL_LIKE = "label, th, legend, dt, .o_form_label, [class*='label'], [class*='caption']";
const MAX_LABEL_TEXT = 40; // a label is short; a longer text is a sentence or a value
const LEFT_REACH = 160; // pixels, from the label's right edge to the control
const ABOVE_REACH = 40; // pixels, from the label's bottom edge to the control
// Inside a label, what is not its words: marks, and the control it may wrap with its options and its value.
const NOT_WORDS = "sup, .o_field_tooltip, .fa, .oi, select, option, input, textarea, button";

// A window opened above the screen: a dialog of Odoo, a modal a screen draws itself with the markup of
// Bootstrap, anything said to be a dialog; a layer fixed on the whole screen is one too (see isLayer).
const WINDOW = ".o_dialog, .modal, [role=dialog], [aria-modal=true]";
// Where the title of a window is, the likeliest first: a window drawn by a screen may have no `.modal-title`.
const WINDOW_TITLES = [".modal-title", "h1, h2, h3, h4, h5, h6", ".fw-bold, strong, b"];
const LAYER_SHARE = 0.9; // of the width and the height of the screen: a fixed layer this large covers it

// What was found beside what, kept while the pointer moves: measuring every label of a screen is slow.
let nearLabels = new WeakMap();
let nearControls = new WeakMap();

/** Forget what was measured: the screen may have been drawn again. */
export function forget() {
    nearLabels = new WeakMap();
    nearControls = new WeakMap();
}

function clean(text) {
    const said = (text || "").replace(/\s+/g, " ").trim();
    return said ? said.slice(0, MAX_LABEL) : null;
}

/** The names of the fields this element sits in, outermost first: `line_ids` for a cell of a list in a form. */
function fieldsAround(el) {
    const names = [];
    let at = el.parentElement?.closest(FIELD);
    while (at) {
        names.unshift(at.getAttribute("name"));
        at = at.parentElement?.closest(FIELD);
    }
    return names;
}

function pathOf(el, name) {
    return [...fieldsAround(el), name].join(".");
}

/**
 * The text a person reads for a label element, without what a widget adds
 * (tooltips, marks) and without what is not shown. Words drawn in separate
 * blocks are kept apart.
 */
export function textOf(el) {
    if (!el) {
        return null;
    }
    const words = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    let before = null;
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        const parent = node.parentElement;
        if (!node.data.trim() || !parent) {
            if (words.length && /\s/.test(node.data)) {
                words.push(" ");
            }
            continue;
        }
        const stripped = parent.closest(NOT_WORDS);
        if (stripped && stripped !== el && el.contains(stripped)) {
            continue;
        }
        range.selectNodeContents(node);
        if (!range.getClientRects().length) {
            continue; // not drawn: the person does not read it
        }
        if (before && before !== parent && !(inline(before) && inline(parent))) {
            words.push(" ");
        }
        words.push(node.data);
        before = parent;
    }
    return clean(words.join(""));
}

function inline(el) {
    return getComputedStyle(el).display === "inline";
}

/** The label that points to the element of this id, with words in it. */
function labelFor(id) {
    if (!id) {
        return null;
    }
    for (const label of document.querySelectorAll(`label[for="${CSS.escape(id)}"]`)) {
        if (!label.closest(OWN) && textOf(label)) {
            return label;
        }
    }
    return null;
}

/** The label of a field, as an element: the one that points to it, else the one of its row in a form. */
export function fieldLabel(el) {
    const withId = el.id ? el : el.querySelector("[id]");
    const found = labelFor(withId?.id);
    if (found) {
        return found;
    }
    // a label in the same row of a form, when it points nowhere: in the cell before the field's,
    // else anywhere in the row (the rows of a group are not drawn alike in every version of Odoo)
    const before = el.closest(".o_wrap_input")?.previousElementSibling;
    const row = el.closest(".o_wrap_field, .o_inner_group > div, tr");
    const inRow =
        (before?.matches(".o_wrap_label") && before.querySelector(".o_form_label, label")) ||
        row?.querySelector(".o_form_label, .o_wrap_label label");
    return inRow && textOf(inRow) ? inRow : null;
}

/** The field a label of a form of Odoo is for. */
function fieldOfLabel(label) {
    const id = label.getAttribute("for");
    const pointed = id && document.getElementById(id);
    const found = pointed?.closest(FIELD);
    if (found) {
        return found;
    }
    // a field shown read-only has no element of that id: the field of the same row
    const inRow = label.closest(".o_wrap_label")?.nextElementSibling?.querySelector(FIELD);
    if (inRow) {
        return inRow;
    }
    // else by the name Odoo builds the id from (`weight_0`), in the same form
    const name = id && id.replace(/_\d+$/, "");
    const form = label.closest(".o_form_renderer, .o_form_view");
    return (name && form?.querySelector(`.o_field_widget[name="${CSS.escape(name)}"]`)) || null;
}

function columnLabel(el) {
    const name = el.getAttribute("data-name") || el.getAttribute("name");
    const table = el.closest("table");
    const header = table?.querySelector(`thead th[data-name="${CSS.escape(name)}"]`);
    return textOf(header?.querySelector(".o_column_title, span") || header) || textOf(el.tagName === "TH" ? el : null);
}

function attributeLabel(el) {
    return clean(el.getAttribute("title") || el.getAttribute("aria-label") || el.dataset.tooltip);
}

function buttonLabel(el) {
    if (el.closest(NAVBAR)) {
        // in the top bar a button may show a name (a person, a company): only what its maker wrote about it
        return attributeLabel(el);
    }
    const stat = el.querySelector(".o_stat_text");
    if (stat) {
        return textOf(stat); // never .o_stat_value: it is a count, a value
    }
    return textOf(el) || attributeLabel(el);
}

/** Where the text of an element is drawn: a label box may be wider than its words (right-aligned labels). */
function textBox(el) {
    const range = document.createRange();
    range.selectNodeContents(el);
    const r = range.getBoundingClientRect();
    return r.width && r.height ? r : el.getBoundingClientRect();
}

function screenOf(el) {
    return windowOf(el) || el.closest(".o_action, .o_action_manager") || document.body;
}

/**
 * A layer fixed on the whole screen, as a screen draws its own windows
 * (a backdrop with a sheet in its middle, without the markup of a modal).
 */
function isLayer(el) {
    if (el === document.body || el === document.documentElement || getComputedStyle(el).position !== "fixed") {
        return false;
    }
    const r = el.getBoundingClientRect();
    return r.width >= window.innerWidth * LAYER_SHARE && r.height >= window.innerHeight * LAYER_SHARE;
}

function isWindow(el) {
    return (el.matches(WINDOW) || isLayer(el)) && !el.closest(OWN);
}

/** The window an element is in, the nearest one; null when it is on the screen itself. */
export function windowOf(el) {
    for (let at = el; at && at !== document.body; at = at.parentElement) {
        if (at.matches(OWN)) {
            return null;
        }
        if (isWindow(at)) {
            return at;
        }
    }
    return null;
}

/** The box a person sees of a window: the content of a modal, the sheet in the middle of a layer. */
function windowBox(win) {
    const content = win.querySelector(".modal-content");
    if (content) {
        return content; // `.o_dialog` and `.modal` themselves have no size, or the size of the screen
    }
    if (!isLayer(win)) {
        return win;
    }
    const sheet = [...win.children].find((child) => {
        const r = child.getBoundingClientRect();
        return r.width && r.height;
    });
    return sheet || win;
}

/**
 * The label a person reads next to a control the page did not tie it to
 * (a screen drawn in absolute positions), as an element: the nearest
 * label-like text on its left on the same line, else the one just above it.
 */
function nearbyLabelElement(el) {
    if (nearLabels.has(el)) {
        const kept = nearLabels.get(el);
        if (!kept || kept.isConnected) {
            return kept;
        }
    }
    const box = el.getBoundingClientRect();
    let best = null;
    let nearest = Infinity;
    for (const candidate of screenOf(el).querySelectorAll(LABEL_LIKE)) {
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
                best = candidate;
                nearest = distance;
            }
        }
    }
    nearLabels.set(el, best);
    return best;
}

/** The label drawn beside a control, as the person reads it. */
export function nearbyLabel(el) {
    return textOf(nearbyLabelElement(el));
}

/** A field that holds one value: all that is inside it is the field. A list or a board in a form is not. */
function isLeaf(field) {
    return !field.querySelector(".o_list_renderer, .o_kanban_renderer");
}

/** What holds this element whole: the cell of a list, a part said whole, a field of one value. */
function holderOf(el) {
    const held = el.closest(`${CELL}, ${WHOLE}`);
    if (held) {
        return held;
    }
    const field = el.closest(FIELD);
    return field && isLeaf(field) ? field : null;
}

/**
 * Whether a control is said by itself: not a part of a field, of a cell or
 * of a part said whole. The box that selects a line is the line.
 */
function isBare(el) {
    return el.matches(BARE) && !el.closest(OWN) && !holderOf(el) && !el.closest(".o_list_record_selector");
}

/** How a bare control is labelled: `{label, also}`, `also` being the element that holds the label, if one does. */
export function controlLabel(el) {
    if (el.dataset.label) {
        return { label: clean(el.dataset.label) };
    }
    if (el.matches(INPUTS)) {
        const aria = clean(el.getAttribute("aria-label"));
        if (aria) {
            return { label: aria };
        }
        const tied = labelFor(el.id) || el.closest("label");
        if (tied && textOf(tied)) {
            return { label: textOf(tied), also: tied };
        }
        if (!el.closest(NAVBAR)) {
            const near = nearbyLabelElement(el);
            if (near) {
                return { label: textOf(near), also: near };
            }
        }
        return { label: clean(el.getAttribute("placeholder")) };
    }
    const own = buttonLabel(el);
    if (own || el.closest(NAVBAR)) {
        return { label: own };
    }
    const near = nearbyLabelElement(el);
    return near ? { label: textOf(near), also: near } : { label: null };
}

/** The bare control a label-like element stands beside, on a screen a suite draws itself. */
function controlBeside(labelLike) {
    if (nearControls.has(labelLike)) {
        const kept = nearControls.get(labelLike);
        if (!kept || kept.isConnected) {
            return kept;
        }
    }
    let found = null;
    for (const control of screenOf(labelLike).querySelectorAll(BARE)) {
        if (isBare(control) && controlLabel(control).also === labelLike) {
            found = control;
            break;
        }
    }
    nearControls.set(labelLike, found);
    return found;
}

function zoneLabel(el) {
    return clean(el.dataset.remarkLabel) || textOf(el.querySelector("h1, h2, h3, h4, h5, h6")) || null;
}

// --- What each thing is, said -------------------------------------------------

function fieldSaid(el) {
    const label = fieldLabel(el);
    return { el, also: label, element: "field", name: pathOf(el, el.getAttribute("name")), label: textOf(label) };
}

function bareSaid(el) {
    // found by its label only: a button or a field, without a name
    return { el, element: el.matches(BARE_BUTTON) ? "button" : "field", name: null, ...controlLabel(el) };
}

/** What a label, or something drawn as one, is the label of. */
function labelled(node) {
    if (node.matches("label.o_form_label, .o_wrap_label")) {
        const label = node.matches("label") ? node : node.querySelector("label.o_form_label");
        const field = label && fieldOfLabel(label);
        if (field) {
            return fieldSaid(field);
        }
    }
    if (node.tagName === "LABEL") {
        const id = node.getAttribute("for");
        const control = (id && document.getElementById(id)) || node.querySelector(INPUTS);
        if (control && !control.closest(OWN)) {
            const field = control.closest(FIELD);
            if (field) {
                return fieldSaid(field);
            }
            if (isBare(control)) {
                return bareSaid(control);
            }
        }
    }
    if (node.matches(LABEL_LIKE) && !node.closest(STANDARD_VIEW) && !node.closest(NAVBAR) && !node.querySelector(BARE)) {
        const control = controlBeside(node);
        if (control) {
            return bareSaid(control);
        }
    }
    return null;
}

/** What this element is, when it is something a person points at; null when it is only a part of something. */
function recognise(node) {
    if (node.matches(CELL)) {
        const name = node.getAttribute("data-name") || node.getAttribute("name");
        return { el: node, element: "column", name: pathOf(node, name), label: columnLabel(node) };
    }
    if (node.matches(FIELD)) {
        return fieldSaid(node);
    }
    const tied = labelled(node);
    if (tied) {
        return tied;
    }
    // before the buttons: a tab is drawn as a link or as a button, from one version of Odoo to the next
    if (node.matches(".o_notebook_headers .nav-link")) {
        // the name of the page, when the view gives one; its title is written in the view
        return { el: node, element: "tab", name: node.getAttribute("name") || null, label: textOf(node) };
    }
    if (node.matches("button[name]") && node.closest(".o_view_controller, .o_dialog, .o_action")) {
        return { el: node, element: "button", name: node.getAttribute("name"), label: buttonLabel(node) };
    }
    if (node.matches("[data-menu-xmlid]")) {
        return { el: node, element: "menu", name: node.dataset.menuXmlid, label: textOf(node) };
    }
    if (isBare(node)) {
        return bareSaid(node);
    }
    if (node.matches("[data-remark]")) {
        return { el: node, element: "zone", name: node.dataset.remark, label: zoneLabel(node) || node.dataset.remark };
    }
    if (node.matches(SECTION)) {
        return { el: node, element: "zone", name: "web.section", label: textOf(node) };
    }
    for (const part of PARTS) {
        if (node.matches(part.selector)) {
            return { el: node, element: "zone", name: part.name, label: null };
        }
    }
    if (node.matches(".modal-content")) {
        return { el: node, element: "screen", name: null, label: null };
    }
    if (isWindow(node)) {
        return { el: windowBox(node), element: "screen", name: null, label: null };
    }
    if (node.matches(".o_action, .o_action_manager")) {
        return { el: node, element: "screen", name: null, label: null };
    }
    return null;
}

/** The title of a group of a form, when it has one. */
function sectionOf(group) {
    return group.querySelector(`:scope > ${SECTION}, :scope > div > ${SECTION}`);
}

/** What is around a thing, outermost first: `{kind, name, label}`. */
function around(found) {
    const within = [];
    for (let at = found.el.parentElement; at; at = at.parentElement) {
        if (at.matches("[data-remark]")) {
            within.unshift({ kind: "zone", name: at.dataset.remark, label: zoneLabel(at) || at.dataset.remark });
        } else if (at.matches(".tab-pane")) {
            const tab = at.closest(".o_notebook")?.querySelector(".o_notebook_headers .nav-link.active");
            if (tab) {
                within.unshift({ kind: "tab", name: tab.getAttribute("name") || null, label: textOf(tab) });
            }
        } else if (at.matches(FIELD)) {
            const name = pathOf(at, at.getAttribute("name"));
            within.unshift({ kind: "field", name, label: textOf(fieldLabel(at)) });
        } else if (at.matches(".o_inner_group, .o_group")) {
            const title = sectionOf(at);
            if (title && title !== found.el && !title.contains(found.el)) {
                within.unshift({ kind: "zone", name: "web.section", label: textOf(title) });
            }
        } else if (SAID_WITH_PART.includes(found.element)) {
            const part = PARTS.find((p) => PARTS_AROUND.includes(p.name) && at.matches(p.selector));
            if (part) {
                within.unshift({ kind: "zone", name: part.name, label: null });
            }
        }
    }
    return within;
}

/** The thing a person points at when the pointer is on `under`, with what is around it; null if none. */
export function thingAt(under) {
    for (let node = holderOf(under) || under; node && node.matches; node = node.parentElement) {
        const found = recognise(node);
        if (found) {
            const also = found.also && found.also !== found.el ? found.also : null;
            return { ...found, also, within: around(found) };
        }
    }
    return null;
}

/**
 * A button the pointer goes through, at (x, y) inside `root`: Odoo draws a
 * button that cannot be pressed so that the pointer does not meet it, and it
 * is often what troubles someone.
 */
function buttonUnder(x, y, root) {
    let found = null;
    let smallest = Infinity;
    for (const button of root.querySelectorAll(BARE_BUTTON)) {
        const r = button.getBoundingClientRect();
        if (x < r.left || x > r.right || y < r.top || y > r.bottom || r.width * r.height >= smallest) {
            continue;
        }
        if (getComputedStyle(button).pointerEvents === "none" && !button.closest(OWN)) {
            found = button;
            smallest = r.width * r.height;
        }
    }
    return found && thingAt(found);
}

/**
 * The row of a table at (x, y): the pointer meets the table itself, not a
 * row, where a row draws no cell (an empty one, the totals under a column
 * that has none).
 */
function rowAt(table, x, y) {
    for (const row of table.rows) {
        const r = row.getBoundingClientRect();
        if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) {
            return row;
        }
    }
    return null;
}

/**
 * The window an element is in (a dialog of Odoo, or one a screen draws
 * itself): the title a person reads at its top; null on the screen itself.
 */
export function dialogOf(el) {
    const win = el && windowOf(el);
    if (!win) {
        return null;
    }
    for (const selector of WINDOW_TITLES) {
        const title = textOf(win.querySelector(selector));
        if (title) {
            return title;
        }
    }
    return clean(win.getAttribute("aria-label"));
}

/**
 * The rectangle to outline for a zone: the thing, with its label when it has
 * one apart. For an area drawn inside a thing (`zone.area`), that area.
 */
export function rectOf(zone) {
    const whole = boxOf(zone);
    const area = zone.area;
    if (!area) {
        return whole;
    }
    const left = whole.left + area.x * whole.width;
    const top = whole.top + area.y * whole.height;
    const right = whole.left + area.x2 * whole.width;
    const bottom = whole.top + area.y2 * whole.height;
    return { left, top, right, bottom, width: right - left, height: bottom - top };
}

function boxOf(zone) {
    const r = zone.el.getBoundingClientRect();
    const box = { left: r.left, top: r.top, right: r.right, bottom: r.bottom };
    const also = zone.also?.isConnected ? zone.also.getBoundingClientRect() : null;
    if (also && also.width && also.height) {
        box.left = Math.min(box.left, also.left);
        box.top = Math.min(box.top, also.top);
        box.right = Math.max(box.right, also.right);
        box.bottom = Math.max(box.bottom, also.bottom);
    }
    return { ...box, width: box.right - box.left, height: box.bottom - box.top };
}

// What an area can hold, as things a person names; a zone only when a suite named it.
const IN_AREA = `${FIELD}, ${CELL}, ${BARE_BUTTON}, ${INPUTS}, [data-label], label, .o_notebook_headers .nav-link, [data-menu-xmlid], [data-remark]`;
const MAX_COVERED = 30;

/** Whether a box holds another, to the pixel. */
function holds(box, rect) {
    return (
        box.left <= rect.left + 1 && box.top <= rect.top + 1 && box.right >= rect.right - 1 && box.bottom >= rect.bottom - 1
    );
}

/** Whether a thing can be the block an area is drawn in: a part of the screen, a list in a form, the screen. */
function isBlock(found) {
    return found.element === "zone" || found.element === "screen" || (found.element === "field" && !isLeaf(found.el));
}

/** Where the first words of a label are drawn: it may be wider than them, or hold its control. */
function wordsBox(label) {
    const walker = document.createTreeWalker(label, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
        if (node.data.trim()) {
            const range = document.createRange();
            range.selectNodeContents(node);
            return range.getBoundingClientRect();
        }
    }
    return label.getBoundingClientRect();
}

/** The things whose middle, or that of the words of their label, is in `rect`, inside `root`, in reading order: `{element, name, label}`. */
function coveredIn(root, rect) {
    const found = new Map();
    for (const el of root.querySelectorAll(IN_AREA)) {
        const r = el.tagName === "LABEL" ? wordsBox(el) : el.getBoundingClientRect();
        const x = r.left + r.width / 2;
        const y = r.top + r.height / 2;
        if (!r.width || !r.height || x < rect.left || x > rect.right || y < rect.top || y > rect.bottom) {
            continue;
        }
        // drawn, and not scrolled out of its box or covered; a greyed button lets the pointer through
        const seen =
            getComputedStyle(el).pointerEvents === "none" ||
            document.elementsFromPoint(x, y).some((under) => el.contains(under));
        const thing = seen && !el.closest(OWN) && thingAt(el);
        if (!thing || thing.el === root || thing.element === "screen" || (!thing.name && !thing.label)) {
            continue;
        }
        if (thing.element === "zone" && !thing.el.matches("[data-remark]")) {
            continue;
        }
        const key = `${thing.element}|${thing.name || ""}|${thing.label || ""}`;
        if (!found.has(key)) {
            const box = thing.el.getBoundingClientRect();
            found.set(key, { element: thing.element, name: thing.name, label: thing.label, top: box.top, left: box.left });
        }
    }
    return [...found.values()]
        .sort((a, b) => a.top - b.top || a.left - b.left)
        .slice(0, MAX_COVERED)
        .map(({ element, name, label }) => ({ element, name, label }));
}

/** `rect` cut to what is inside `box`. */
function cut(rect, box) {
    const within = (value, from, to) => Math.min(to, Math.max(from, value));
    return {
        left: within(rect.left, box.left, box.right),
        top: within(rect.top, box.top, box.bottom),
        right: within(rect.right, box.left, box.right),
        bottom: within(rect.bottom, box.top, box.bottom),
    };
}

/**
 * The area drawn from `from` to `to` (`{x, y}` each), as a zone: the
 * smallest part of the screen that holds it whole (`el`, said as a click
 * there would say it), `area` where it is in that part (`{x, y, x2, y2}`,
 * from 0 to 1), and `covers` the things inside it. An area begun in a window
 * stays in that window. Null when there is nothing under it.
 */
export function areaAt(from, to) {
    let rect = {
        left: Math.min(from.x, to.x),
        top: Math.min(from.y, to.y),
        right: Math.max(from.x, to.x),
        bottom: Math.max(from.y, to.y),
    };
    const under = document.elementsFromPoint(from.x, from.y).find((el) => !el.closest(OWN));
    if (!under) {
        return null;
    }
    const win = windowOf(under);
    if (win) {
        rect = cut(rect, windowBox(win).getBoundingClientRect());
    }
    let block = null;
    for (let node = under; node && node.matches && !block; node = node.parentElement) {
        const found = recognise(node);
        if (found && isBlock(found) && holds(boxOf(found), rect)) {
            block = found;
        }
    }
    if (!block) {
        // across two parts of a screen (the top bar and what is below): the screen itself
        const el = win ? windowBox(win) : document.querySelector(".o_action_manager > .o_action, .o_action_manager");
        if (!el) {
            return null;
        }
        block = { el, element: "screen", name: null, label: null };
    }
    const also = block.also && block.also !== block.el ? block.also : null;
    const zone = { ...block, also, within: around(block) };
    const box = boxOf(zone);
    rect = cut(rect, box);
    const width = box.right - box.left;
    const height = box.bottom - box.top;
    if (!width || !height) {
        return null;
    }
    const part = (value, start, size) => Math.round(((value - start) / size) * 1000) / 1000;
    const area = {
        x: part(rect.left, box.left, width),
        y: part(rect.top, box.top, height),
        x2: part(rect.right, box.left, width),
        y2: part(rect.bottom, box.top, height),
    };
    return { ...zone, area, covers: coveredIn(zone.el, rect) };
}

/** Where (x, y) is in the rectangle of a zone, from its left and its top: `{x, y}`, each from 0 to 1. */
function share(zone, x, y) {
    const r = rectOf(zone);
    if (!r.width || !r.height) {
        return null;
    }
    const part = (value, from, size) => Math.round(Math.min(1, Math.max(0, (value - from) / size)) * 1000) / 1000;
    return { x: part(x, r.left, r.width), y: part(y, r.top, r.height) };
}

/**
 * The zone under (x, y): `{el, also, element, name, label, within, at}`, or
 * null. `el` is the thing, `also` its label when it is drawn apart, `within`
 * what is around it, outermost first, `at` where (x, y) is in it.
 *
 * Looks through what is stacked above the content (an overlay, a
 * transparent layer); stops on the module's own elements.
 */
export function zoneAt(x, y) {
    for (const under of document.elementsFromPoint(x, y)) {
        if (under.closest(OWN)) {
            return null;
        }
        const found = thingAt((under.tagName === "TABLE" && rowAt(under, x, y)) || under);
        if (found) {
            // only a part of the screen was met: a button the pointer goes through may stand there
            const coarse = found.element === "screen" || found.element === "zone";
            const zone = (coarse && buttonUnder(x, y, found.el)) || found;
            return { ...zone, at: share(zone, x, y) };
        }
    }
    return null;
}
