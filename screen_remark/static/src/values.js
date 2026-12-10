/**
 * The values the page shows when someone points at it, as lines of text:
 * the tabs open, the line of a table pointed at, the fields with what they
 * hold (typed and not saved too), the messages. Text only: light to keep,
 * quick to read. No password, no hidden field, no other line of a table.
 *
 * Plain DOM, as zone.js of screen_point, whose names of Odoo it shares
 * (odoo_dom.js).
 */

import { _t } from "@web/core/l10n/translation";
import { AROUND } from "@screen_point/context";
import {
    ACTION_MANAGER,
    ALERT,
    BOARD,
    BUTTON_LIKE,
    DROPDOWN,
    FIELD,
    LAST_BREADCRUMB,
    NAV,
    NAV_OPEN,
    NOTIFICATION,
} from "@screen_point/odoo_dom";
import { controlLabel, fieldLabel, OWN, textOf, windowOf } from "@screen_point/zone";

const CONTROLS = "input, select, textarea";
const UNSEEN = new Set(["password", "hidden", "file", "button", "submit", "reset", "image"]);
const CHROME = `${OWN}, nav, button, ${BUTTON_LIKE}, ${NAV}, [role=tab], [role=menu], ${DROPDOWN}`;
const ROWS = "tbody tr, [role=row]";
const MAX_VALUE = 80;
const MAX_LABEL = 60;
const MAX_LINES = 80;
const MAX_TEXT = 4000;
const ARROW = " ←"; // beside the value pointed at

const drawn = (el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden";

function short(text, max = MAX_VALUE) {
    const said = (text || "").replace(/\s+/g, " ").trim();
    return said.length > max ? `${said.slice(0, max - 1)}…` : said;
}

/** What a control holds, as the person sees it; null for one whose value is never read. */
function held(control) {
    if (UNSEEN.has(control.type) || /password/.test(control.autocomplete || "")) {
        return null;
    }
    if (control.type === "checkbox" || control.type === "radio") {
        return control.checked ? _t("yes") : _t("no");
    }
    if (control.tagName === "SELECT") {
        return short([...control.selectedOptions].map((o) => o.text).join(", "));
    }
    return short(control.value);
}

/** What a cell or a part shows: what its controls hold, else its words. */
function shownBy(el) {
    const controls = [...el.querySelectorAll(CONTROLS)].filter(drawn);
    const values = controls.map(held).filter((v) => v !== null && v !== "");
    return controls.length ? values.join(", ") : short(el.innerText);
}

const pair = (label, value) => `${short(label, MAX_LABEL).replace(/\s*:$/, "")}: ${value || "—"}`;

function tabsOpen(scope) {
    const open = [...scope.querySelectorAll(`${NAV_OPEN}, [role=tab][aria-selected=true]`)].filter(
        (el) => drawn(el) && !el.closest(OWN)
    );
    return [...new Set(open.map((el) => short(textOf(el), MAX_LABEL)).filter(Boolean))].join(AROUND);
}

/** The line of a table `el` is in, `{column: value}` line by line; the cell pointed at marked. */
function lineOf(el) {
    const row = el?.closest(ROWS);
    if (!row || !row.closest("table, [role=table], [role=grid]")) {
        return [];
    }
    const table = row.closest("table, [role=table], [role=grid]");
    const head = table.querySelector("thead tr:last-child");
    const headers = head ? [...head.children] : [];
    const lines = [];
    [...row.children].forEach((cell, i) => {
        if (!drawn(cell)) {
            return;
        }
        const column = textOf(headers[i]) || cell.dataset.label;
        const value = shownBy(cell);
        if (column && (value || cell.contains(el))) {
            lines.push(pair(column, value) + (cell.contains(el) ? ARROW : ""));
        }
    });
    return lines;
}

/** The fields of the screen, and what is drawn as a label beside its value; the one pointed at marked. */
function fieldsOf(scope, pointed) {
    const found = []; // [element, line], put back in the order of the page
    const taken = new Set();
    const outside = (el) => !el.closest(OWN) && !el.closest("thead, tbody") && drawn(el);
    const add = (el, label, value) => {
        const here = !!pointed && (el === pointed || el.contains(pointed));
        if (label && (value || here)) {
            found.push([el, pair(label, value) + (here ? ARROW : "")]);
        }
    };
    for (const field of scope.querySelectorAll(FIELD)) {
        if (!outside(field) || field.querySelector(`table, ${BOARD}`)) {
            continue;
        }
        const label = textOf(fieldLabel(field)) || field.getAttribute("name");
        add(field, label, shownBy(field));
        taken.add(field);
    }
    for (const control of scope.querySelectorAll(CONTROLS)) {
        if (!outside(control) || control.closest(CHROME) || [...taken].some((field) => field.contains(control))) {
            continue;
        }
        const value = held(control);
        // an unchecked box, an empty field with no name: nothing to say
        if (value !== null) {
            add(control, controlLabel(control).label || control.getAttribute("placeholder"), value);
        }
    }
    // a screen drawn by a suite: "Qty <span>1</span>", a term and its definition, a line of two cells
    for (const el of scope.querySelectorAll("div, li, p")) {
        const [child] = el.children;
        if (el.children.length !== 1 || !child.matches("span, b, strong, em") || !outside(el) || el.closest(CHROME)) {
            continue;
        }
        // words after the value make a sentence, not a label and its value
        if (child.nextSibling?.textContent.trim()) {
            continue;
        }
        const words = [...el.childNodes].filter((n) => n.nodeType === Node.TEXT_NODE).map((n) => n.data);
        const label = short(words.join(" "), MAX_VALUE);
        const value = short(child.innerText);
        if (label && label.length <= MAX_LABEL && value && !child.querySelector(CONTROLS)) {
            add(el, label, value);
        }
    }
    for (const term of scope.querySelectorAll("dt")) {
        const definition = term.nextElementSibling;
        if (definition?.matches("dd") && outside(term)) {
            add(definition, textOf(term), short(definition.innerText));
        }
    }
    found.sort(([a], [b]) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1));
    return [...new Set(found.map(([, line]) => line))];
}

/** The words of a message, without those of the buttons and lists it may hold. */
function wordsOf(message) {
    const controls = [...message.querySelectorAll(`button, ${BUTTON_LIKE}, select, option`)];
    const acting = new Set(controls.flatMap((el) => (el.innerText || el.textContent).split("\n").map((t) => t.trim())));
    const lines = message.innerText.split("\n").map((line) => line.trim());
    return short(lines.filter((line) => line && !acting.has(line)).join(" \u00b7 "), 200);
}

function messagesOf(scope) {
    const said = [...scope.querySelectorAll(`${ALERT}, [role=alert]`), ...document.querySelectorAll(NOTIFICATION)];
    return [...new Set(said.filter((el) => drawn(el) && !el.closest(OWN)).map(wordsOf))].filter(Boolean);
}

/**
 * What the page shows now, `zone` (as zoneAt found it, or null) being what
 * was pointed at; empty when it shows nothing to say.
 */
export function valuesShown(zone) {
    const pointed = zone && zone.element !== "screen" && !zone.area ? zone.el : null;
    const scope =
        (zone?.el && windowOf(zone.el)) || document.querySelector(ACTION_MANAGER) || document.body;
    const lines = [];
    const part = (title, items) => items.length && lines.push(title, ...items.map((item) => `  ${item}`));
    const title = [...scope.querySelectorAll(`h1, h2, h3, ${LAST_BREADCRUMB}, [class*='title']`)].find(
        (el) => drawn(el) && !el.closest(OWN) && short(el.innerText).length > 0 && el.innerText.length <= MAX_VALUE
    );
    const open = [title && short(title.innerText), tabsOpen(scope)].filter(Boolean).join(AROUND);
    if (open) {
        lines.push(_t("Open: %s", open));
    }
    // a column header is not a line: only a cell of the body gives its line
    part(_t("Line pointed at"), lineOf(zone?.hit?.el?.isConnected ? zone.hit.el : pointed));
    part(_t("Fields"), fieldsOf(scope, pointed));
    part(_t("Messages"), messagesOf(scope));
    return lines.slice(0, MAX_LINES).join("\n").slice(0, MAX_TEXT);
}
