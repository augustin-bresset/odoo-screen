/**
 * What a screen says it is showing, beyond its address: a record it loaded
 * by itself, a tab it draws, a line of a table. The page cannot guess it, so
 * the screen declares it in its own markup (see the README), without
 * depending on this module:
 *
 * - `data-remark-where`: the words the person reads ("Model R123 › Labor");
 * - `data-remark-state`: JSON, `{"<screen>": {<member>: <id, flag or name>}}`,
 *   given back to the screen by "Go there" of screen_remark in
 *   `sessionStorage`, under `screen_remark:restore`.
 *
 * The attributes keep the name they had when remarking was the only mode:
 * the screens of the suites declare them.
 *
 * Plain DOM, as zone.js.
 */

import { ACTION_MANAGER } from "./odoo_dom";

export const AROUND = " \u203a "; // between the labels of what is around a thing, outermost first
export const RESTORE = "screen_remark:restore";

const WHERE = "data-remark-where";
const STATE = "data-remark-state";
const MAX_WHERE = 300;
const MAX_STATE = 1000;

const isMembers = (value) => !!value && typeof value === "object" && !Array.isArray(value);

function declaring() {
    return [...document.querySelectorAll(`${ACTION_MANAGER} [${STATE}]`)].filter((el) => el.getClientRects().length);
}

/** The state the screen shown declares now, as `{"<screen>": {...}}`; empty when it declares none. */
export function stateShown() {
    const state = {};
    for (const el of declaring()) {
        try {
            const said = JSON.parse(el.getAttribute(STATE));
            if (isMembers(said)) {
                Object.assign(state, said);
            }
        } catch {
            // not JSON: the screen declares nothing there
        }
    }
    return state;
}

/** Whether the screen shows again all that `wanted` holds. */
export function shows(wanted) {
    const shown = stateShown();
    return Object.entries(wanted).every(
        ([screen, members]) =>
            isMembers(members) &&
            Object.entries(members).every(([name, value]) => (shown[screen]?.[name] ?? null) === value)
    );
}

/**
 * What the screen says where `el` is: `{screen_context, screen_state}`, each
 * only when there is some. The words are those of the screen, then those of
 * what is around `el` (the line it is in); the state is the screen's.
 */
export function contextOf(el) {
    const said = new Set(declaring());
    for (let node = el; node; node = node.parentElement) {
        if (node.hasAttribute(WHERE)) {
            said.add(node);
        }
    }
    const outermostFirst = [...said].sort((a, b) =>
        a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING ? -1 : 1
    );
    const words = outermostFirst.map((node) => (node.getAttribute(WHERE) || "").trim()).filter(Boolean);
    const state = stateShown();
    const place = {};
    if (words.length) {
        place.screen_context = words.join(AROUND).slice(0, MAX_WHERE);
    }
    const kept = Object.keys(state).length ? JSON.stringify(state) : "";
    if (kept && kept.length <= MAX_STATE) {
        place.screen_state = kept;
    }
    return place;
}
