/**
 * The way back of zone.js: the thing a remark points at, found again on its
 * screen by the names the remark kept of it, to show it ("Go there").
 *
 * Plain DOM, as zone.js. Each element that could be the thing is said by
 * zone.js, and kept when it is said as the remark said it: the same kind,
 * the same name (without a name, the same label), around it the same
 * things. A label is in the words of the remark's author: a thing without a
 * name is found again only on a screen in that language.
 */

import { namesOf } from "./place";
import { BARE, dialogOf, OWN, PARTS, SECTION, thingAt } from "./zone";

// The parts a screen has many of: which one was pointed at is not kept (it would be a value), only where they are.
const MANY = {
    "web.row": ".o_list_renderer",
    "web.group": ".o_list_renderer",
    "web.card": ".o_kanban_renderer",
    "web.kanban_column": ".o_kanban_renderer",
};
// A menu of the top bar may be in a menu that is closed: then the menus of the bar are shown.
const MENUS = ".o_menu_sections";

const lastOf = (path) => path.split(".").pop();

function shown(el) {
    return el.isConnected && !el.closest(OWN) && el.getClientRects().length > 0;
}

/** The elements that may be said as the thing a remark points at. */
function candidatesOf(spot) {
    const name = spot.field;
    const quoted = name && CSS.escape(name);
    switch (spot.element) {
        case "field":
            return name ? `.o_field_widget[name="${CSS.escape(lastOf(name))}"]` : BARE;
        case "column": {
            const column = CSS.escape(lastOf(name || ""));
            return name ? `th[data-name="${column}"], .o_list_renderer td[name="${column}"]` : null;
        }
        case "button":
            return name ? `button[name="${quoted}"]` : BARE;
        case "tab":
            return name ? `.o_notebook_headers .nav-link[name="${quoted}"]` : ".o_notebook_headers .nav-link";
        case "menu":
            return name ? `[data-menu-xmlid="${quoted}"]` : null;
        case "zone":
            if (name === "web.section") {
                return SECTION;
            }
            return PARTS.find((part) => part.name === name)?.selector || (name ? `[data-remark="${quoted}"]` : null);
    }
    return null;
}

/** Whether zone.js says `zone` as the remark said its thing; `around` too: with what is around it. */
function saidAs(zone, spot, around) {
    if (zone.element !== spot.element || (zone.name || "") !== (spot.field || "")) {
        return false;
    }
    // without a name, the label tells it; the titles of a form share a name, and are told apart by theirs
    if ((!spot.field || spot.field === "web.section") && (zone.label || "") !== (spot.label || "")) {
        return false;
    }
    return !around || namesOf(zone.within) === (spot.within || "");
}

/** The whole of the screen under the dialogs: what is pointed at as "the screen". */
function screenZone() {
    const el = document.querySelector(".o_action_manager > .o_action") || document.querySelector(".o_action_manager");
    return el && shown(el) ? { el, element: "screen", name: null, label: null } : null;
}

/**
 * The thing `spot` points at, on the screen as it is drawn now:
 * `{zone, exact}` when found (`exact`: with all that was around it), `{zone,
 * many}` when only where it is can be found (a line of a list, a card),
 * null when it is not there.
 *
 * `spot` is as the server gives it: `{element, field, label, within, dialog}`,
 * and for an area `{at_x, at_y, to_x, to_y}`: the area is then drawn again in
 * the thing found (not in one of many).
 *
 * A thing of a dialog is looked for in the dialog of the same title only, and
 * found when the screen opens that dialog again (a state it declared).
 */
export function findSpot(spot) {
    const found = findThing(spot);
    if (found && !found.many && (spot.to_x || spot.to_y)) {
        found.zone = { ...found.zone, area: { x: spot.at_x || 0, y: spot.at_y || 0, x2: spot.to_x, y2: spot.to_y } };
    }
    return found;
}

function findThing(spot) {
    if (!spot) {
        return null;
    }
    if (spot.element === "screen") {
        if (spot.dialog) {
            return null; // the whole of a dialog is not outlined
        }
        const zone = screenZone();
        return zone && { zone, exact: true };
    }
    const selector = candidatesOf(spot);
    const said = [];
    for (const el of selector ? document.querySelectorAll(selector) : []) {
        if (!shown(el) || (spot.dialog && dialogOf(el) !== spot.dialog)) {
            continue;
        }
        const zone = thingAt(el);
        if (!zone || !saidAs(zone, spot, false)) {
            continue;
        }
        if (saidAs(zone, spot, true)) {
            said.unshift(zone); // what is around it is the same too: this one first
            break;
        }
        said.push(zone);
    }
    const zone = said[0];
    if (zone && MANY[spot.field]) {
        const where = zone.el.closest(MANY[spot.field]);
        return where && { zone: { el: where, element: "zone", name: spot.field, label: null }, many: true };
    }
    if (zone) {
        return { zone, exact: saidAs(zone, spot, true) };
    }
    if (spot.element === "menu") {
        const menus = document.querySelector(MENUS);
        if (menus && shown(menus)) {
            return { zone: { el: menus, element: "zone", name: "web.navbar", label: null }, many: true };
        }
    }
    return null;
}

/**
 * Open the next tab the thing is in, when it is not the one shown (a form
 * draws only the page of its tab that is open). The name of each tab
 * opened is added to `opened`; true when one was opened now.
 */
export function openTabOf(spot, opened) {
    for (const part of (spot?.within || "").split(",")) {
        const [kind, name] = part.split(":");
        if (kind !== "tab" || !name || opened.has(name)) {
            continue;
        }
        const tab = document.querySelector(`.o_notebook_headers .nav-link[name="${CSS.escape(name)}"]`);
        if (!tab || !shown(tab)) {
            continue;
        }
        opened.add(name);
        if (!tab.classList.contains("active")) {
            tab.click();
            return true;
        }
    }
    return false;
}
