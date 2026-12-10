/**
 * What the modules of pointing take from OWL and from the web client of
 * Odoo, in one place: the other files import from here, never from
 * "@odoo/owl" or "@web/...". Written for Odoo 20 (OWL 3). A module that
 * builds a mode on this one takes them from here too (see screen_remark's
 * own odoo.js, which adds what only it needs).
 *
 * At a version jump of Odoo, this file is the one that changes. What it
 * cannot hide is in the templates: an element is named by `t-ref`, the
 * one line that differs between OWL 2 and OWL 3. The names Odoo writes in
 * its pages are apart, in odoo_dom.js.
 *
 * One exception: `_t` is imported where it is used, straight from
 * "@web/core/l10n/translation". Odoo reads that import to know which
 * module a term belongs to; it is the same in every version.
 */

import { Component, onMounted, onWillUnmount, proxy, signal } from "@odoo/owl";
import { useLayoutEffect } from "@web/owl2/utils";

import { registry } from "@web/core/registry";

export { Component, onMounted, onWillUnmount };
export { browser } from "@web/core/browser/browser";
export { useService } from "@web/core/utils/hooks";

// --- What a module adds to the web client --------------------------------------
//
// Odoo 20 keeps the registry of services, and a service written as
// `{dependencies, start}`, as a layer it means to remove: services become
// plugins. The day they do, the four functions below are what changes.

/**
 * A service of the web client, read by `useService(name)` in a component:
 * `start(env, services)` is called once, with the services named in
 * `dependencies`, and answers what the service is.
 */
export function defineService(name, dependencies, start) {
    registry.category("services").add(name, { dependencies, start });
}

/** A component drawn in the bar at the top, among the icons on the right; a lower `sequence` is further right. */
export function addSystray(name, Component, sequence) {
    registry.category("systray").add(name, { Component }, { sequence });
}

/** A component drawn once above every screen, for as long as the web client is. */
export function addMainComponent(name, Component) {
    registry.category("main_components").add(name, { Component });
}

/** What the tag of a client action runs: `run(env, action)`, called when the server answers that action. */
export function addAction(tag, run) {
    registry.category("actions").add(tag, run);
}

/** A state shared by a service and its components: a change redraws those that follow it. */
export function sharedState(values) {
    return proxy(values);
}

/**
 * In `setup()`: the component is redrawn when `state` (a shared state) changes.
 * OWL 3 redraws a component on what its template reads: nothing to subscribe.
 */
export function useSharedState(state) {
    return state;
}

/** In `setup()`: the component's own state; a change redraws it. */
export function useOwnState(values) {
    return proxy(values);
}

/**
 * In `setup()`: an element of the template. The answer is a function:
 * `el()` is the element, or null before it is drawn. OWL 3 names it by the
 * property that holds it: `this.outline = useElement("outline")` is drawn
 * with `t-ref="this.outline"` (the name is kept for OWL 2).
 */
export function useElement() {
    return signal.ref();
}

/**
 * In `setup()`: run `effect(...deps())` once drawn, and again when the
 * dependencies change; what it returns is called to undo it.
 */
export function useEffectOn(effect, deps) {
    useLayoutEffect(effect, deps);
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

/**
 * The view an element is drawn in, as the web client knows it: `{model, view}`
 * (`view` only when its type is known), or null when it is in none. A window
 * opened above a screen (a wizard, the form of a line) shows a model of its
 * own, which the action of the screen does not tell: `shownNow` says the
 * screen, this says the view around `el`, the nearest one. `selector` is what
 * the root of a view matches in the page (`VIEW`, in odoo_dom.js).
 *
 * Read in the tree of components of the web client, by the names OWL 3 gives
 * its nodes: where they have changed, the answer is null.
 */
export function viewAt(el, selector) {
    return (
        attempt(() => {
            let found = null;
            const look = (node) => {
                const props = node.component?.props;
                if (props && typeof props.resModel === "string") {
                    const root = node.bdom?.firstNode?.();
                    if (root instanceof Element && root.matches(selector) && root.contains(el)) {
                        const view = typeof props.type === "string" ? props.type : found?.root === root && found.view;
                        found = { root, model: props.resModel, view: view || null };
                    }
                }
                for (const child of Object.values(node.children || {})) {
                    look(child);
                }
            };
            look(odoo.__WOWL_DEBUG__.root.__owl__);
            return found && { model: found.model, ...(found.view && { view: found.view }) };
        }) || null
    );
}
