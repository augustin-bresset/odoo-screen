/**
 * Which screen a zone is on, as Odoo names it: the action, the view, the
 * model, the record, the menu, the address. Each member only when it is
 * known; a member that cannot be read is left out, and the remark is still
 * made.
 */

import { dialogOf } from "./zone";

const MAX_URL = 500;

function attempt(read) {
    try {
        return read();
    } catch {
        return undefined;
    }
}

/** The place of `zone`, read from the action and menu services at this instant. */
export function placeOf(services, zone) {
    const place = {};
    const controller = attempt(() => services.action.currentController);
    const action = controller?.action || {};
    const client = action.type === "ir.actions.client";

    const screen = action.xml_id || (client && action.tag) || (action.id && `action-${action.id}`);
    if (screen) {
        place.screen = String(screen);
    }
    const view = client ? "client" : attempt(() => controller.view?.type);
    if (view) {
        place.view = view;
    }
    const model = !client && attempt(() => controller.props?.resModel);
    if (model) {
        place.record_type = model;
    }
    const record = attempt(() => controller.currentState?.resId ?? controller.props?.resId);
    if (view === "form" && Number.isInteger(record) && record > 0) {
        place.record = record;
    }
    const menu = attempt(() => services.menu.getCurrentApp()?.xmlid);
    if (menu) {
        place.menu = menu;
    }
    place.url = (window.location.pathname + window.location.search).slice(0, MAX_URL);

    // The name of the screen, as the person reads it: the action's, never a record's.
    const screenName = attempt(() => action.name); // not the controller's display name: on a form, a record's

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
    }
    return { place, screenName: screenName ? String(screenName) : null };
}
