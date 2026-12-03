/**
 * Which screen a zone is on, as Odoo names it: the action, the view, the
 * model, the record, the menu, the address. Each member only when it is
 * known; a member that cannot be read is left out, and the remark is still
 * made.
 *
 * Plain values in, plain values out: what the web client shows is read by
 * `shownNow` (odoo.js). What is around the zone in the page (a tab, a list,
 * a zone a suite named) is kept beside it.
 */

import { AROUND, contextOf } from "./context";
import { dialogOf } from "./zone";

const MAX_URL = 500;
const MAX_COVERS = 1000; // characters of names, and of labels, of what an area holds
const MAX_COVERS_LABEL = 500;
const NAME = /^[A-Za-z0-9_.:-]+$/; // what the server keeps of a name; a comma parts two of them

/** What is around a thing, by name for the keeper: `tab:lines,field:line_ids`; what has no name is left out. */
export function namesOf(within) {
    return (within || [])
        .filter((a) => a.name && NAME.test(a.name))
        .map((a) => `${a.kind}:${a.name}`)
        .join(",");
}

/** As many whole items as `max` characters hold, joined; each once. */
function joined(items, separator, max) {
    let said = "";
    for (const item of new Set(items)) {
        const next = said ? `${said}${separator}${item}` : item;
        if (next.length > max) {
            break;
        }
        said = next;
    }
    return said;
}

/** The place of `zone` on the screen `shown` (see `shownNow`), at the address `url`. */
export function placeOf(shown, zone, url = window.location.pathname + window.location.search) {
    const place = {};
    const action = shown.action || {};
    const client = action.type === "ir.actions.client";

    const screen = action.xml_id || (client && action.tag) || (action.id && `action-${action.id}`);
    if (screen) {
        place.screen = String(screen);
    }
    const view = client ? "client" : shown.view;
    if (view) {
        place.view = view;
    }
    if (!client && shown.model) {
        place.record_type = shown.model;
    }
    if (view === "form" && Number.isInteger(shown.record) && shown.record > 0) {
        place.record = shown.record;
    }
    if (shown.app) {
        place.menu = shown.app;
    }
    place.url = url.slice(0, MAX_URL);

    // The name of the screen, as the person reads it: the action's, never a record's
    // (not the controller's display name: on a form, it is a record's).
    const screenName = action.name;

    const dialog = zone?.el ? dialogOf(zone.el) : null;
    if (dialog) {
        place.dialog = dialog;
        delete place.record; // the record under the dialog is not the dialog's
    }

    if (zone) {
        place.element = zone.element;
        if (zone.name) {
            place.field = zone.name;
        }
        const label = zone.element === "screen" ? dialog || screenName : zone.label;
        if (label) {
            place.label = label;
        }
        // What is around it: by name for the keeper (`tab:lines,field:line_ids`), by label for the person.
        const around = zone.within || [];
        const names = namesOf(around);
        if (names) {
            place.within = names;
        }
        if (zone.at) {
            // where in the thing the click was: "Go there" puts a point there
            place.at_x = zone.at.x;
            place.at_y = zone.at.y;
        }
        const labels = around.map((a) => a.label).filter(Boolean);
        if (labels.length) {
            place.within_label = labels.join(AROUND);
        }
    }
    if (zone?.area) {
        // the area, from its first corner to the other, as shares of the part it is drawn in
        const { x, y, x2, y2 } = zone.area;
        Object.assign(place, { at_x: x, at_y: y, to_x: x2, to_y: y2 });
        const covers = zone.covers || [];
        const names = covers.filter((c) => c.name && NAME.test(c.name)).map((c) => `${c.element}:${c.name}`);
        const said = covers.map((c) => c.label).filter(Boolean);
        if (names.length) {
            place.covers = joined(names, ",", MAX_COVERS);
        }
        if (said.length) {
            place.covers_label = joined(said, ", ", MAX_COVERS_LABEL);
        }
    }
    if (zone) {
        // what the screen says it shows: a record it loaded, a tab it draws, the line pointed at
        Object.assign(place, contextOf(zone.area ? zone.el : zone.hit?.el || zone.el));
    }
    // What tells this place from another on the same screen: two things may share a label.
    const members = ["screen", "record_type", "view", "dialog", "element", "field", "within", "label"];
    let key = members.map((member) => place[member] || "").join("|");
    if (zone?.area) {
        // what is typed about an area is not what is typed about the part it is in
        key += `|area|${place.covers || place.covers_label || ""}`;
    }
    if (place.screen_context) {
        key += `|${place.screen_context}`; // typed about one record, not offered again on another
    }
    return { place, screenName: screenName ? String(screenName) : null, key };
}
