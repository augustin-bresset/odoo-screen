/**
 * What the module takes from OWL and from the web client of Odoo, in one
 * place: the other files import from here, never from "@odoo/owl" or
 * "@web/...". Written for Odoo 18 (OWL 2).
 *
 * At a version jump of Odoo, this file is the one that changes. What it
 * cannot hide is in the templates: an element is named by `t-ref`, the
 * one line that differs between OWL 2 and OWL 3.
 *
 * One exception: `_t` is imported where it is used, straight from
 * "@web/core/l10n/translation". Odoo reads that import to know which
 * module a term belongs to; it is the same in every version.
 */

import { Component, onMounted, onWillUnmount, reactive, useEffect, useRef, useState } from "@odoo/owl";

export { Component, onMounted, onWillUnmount };
export { browser } from "@web/core/browser/browser";
export { Dropdown } from "@web/core/dropdown/dropdown";
export { deserializeDateTime, formatDateTime } from "@web/core/l10n/dates";
export { registry } from "@web/core/registry";
export { useService } from "@web/core/utils/hooks";

/** A state shared by a service and its components: a change redraws those that follow it. */
export function sharedState(values) {
    return reactive(values);
}

/** In `setup()`: the component is redrawn when `state` (a shared state) changes. */
export function useSharedState(state) {
    return useState(state);
}

/** In `setup()`: the component's own state; a change redraws it. */
export function useOwnState(values) {
    return useState(values);
}

/**
 * In `setup()`: the element of the template named `name` (`t-ref="name"`).
 * The answer is a function: `el()` is the element, or null before it is drawn.
 */
export function useElement(name) {
    const ref = useRef(name);
    return () => ref.el;
}

/**
 * In `setup()`: run `effect(...deps())` once drawn, and again when the
 * dependencies change; what it returns is called to undo it.
 */
export function useEffectOn(effect, deps) {
    useEffect(effect, deps);
}

/**
 * The bus of the web client, and the event it sends once a screen is
 * drawn: `env.bus.addEventListener(SCREEN_SHOWN, ...)`.
 */
export const SCREEN_SHOWN = "ACTION_MANAGER:UI-UPDATED";

function attempt(read) {
    try {
        return read();
    } catch {
        return undefined;
    }
}

/**
 * What the web client shows at this instant, read from its services
 * `action` and `menu`: the action (`{type, xml_id, tag, id, name}`), the
 * type of its view, its model, its record, and the app of the menu. A
 * member that cannot be read is undefined.
 */
export function shownNow({ action, menu }) {
    const controller = attempt(() => action.currentController);
    return {
        action: controller?.action || {},
        view: attempt(() => controller.view?.type),
        model: attempt(() => controller.props?.resModel),
        record: attempt(() => controller.currentState?.resId ?? controller.props?.resId),
        app: attempt(() => menu.getCurrentApp()?.xmlid),
    };
}
