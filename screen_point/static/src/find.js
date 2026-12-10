/**
 * The way back of zone.js: a thing that was pointed at, found again on its
 * screen by the names kept of it (its place, see place.js), to show it.
 *
 * Plain DOM, as zone.js. Each element that could be the thing is said by
 * zone.js, and kept when it is said as it was said then: the same kind,
 * the same name (without a name, the same label), around it the same
 * things. A label is in the words of who pointed: a thing without a name is
 * found again only on a screen in that language.
 */

import {
    ACTION_MANAGER,
    BOARD,
    buttonNamed,
    columnNamed,
    fieldNamed,
    LIST,
    MENUS,
    menuNamed,
    SCREEN,
    SECTION,
    TAB,
    tabNamed,
} from "./odoo_dom";
import { namesOf } from "./place";
import { BARE, dialogOf, OWN, PARTS, thingAt } from "./zone";

// The parts a screen has many of: which one was pointed at is not kept (it would be a value), only where they are.
const MANY = {
    "web.row": LIST,
    "web.group": LIST,
    "web.card": BOARD,
    "web.kanban_column": BOARD,
};

const lastOf = (path) => path.split(".").pop();

function shown(el) {
    return el.isConnected && !el.closest(OWN) && el.getClientRects().length > 0;
}

/** The elements that may be said as the thing `spot` points at. */
function candidatesOf(spot) {
    const name = spot.field;
    switch (spot.element) {
        case "field":
            return name ? fieldNamed(lastOf(name)) : BARE;
        case "column":
            return name ? columnNamed(lastOf(name)) : null;
        case "button":
            return name ? buttonNamed(name) : BARE;
        case "tab":
            return name ? tabNamed(name) : TAB;
        case "menu":
            return name ? menuNamed(name) : null;
        case "zone":
            if (name === "web.section") {
                return SECTION;
            }
            return (
                PARTS.find((part) => part.name === name)?.selector || (name ? `[data-remark="${CSS.escape(name)}"]` : null)
            );
    }
    return null;
}

/** Whether zone.js says `zone` as `spot` said its thing; `around` too: with what is around it. */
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
    const el = document.querySelector(SCREEN) || document.querySelector(ACTION_MANAGER);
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
        // a menu of the top bar may be in a menu that is closed: then the menus of the bar are shown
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
        const tab = document.querySelector(tabNamed(name));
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
