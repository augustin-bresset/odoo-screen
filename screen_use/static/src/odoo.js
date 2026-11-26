/**
 * What the module takes from the web client of Odoo, in one place: the
 * other file imports from here, never from "@web/...". Written for
 * Odoo 20. At a version jump of Odoo, this file is the one that changes.
 */

import { rpc, rpcBus } from "@web/core/network/rpc";

export { browser } from "@web/core/browser/browser";
export { registry } from "@web/core/registry";

/** Ask the module's own address; a failure shows nothing to the person. */
export function ask(url, params) {
    return rpc(url, params, { silent: true });
}

// Where the interface calls a method of a model, and a button of a view.
const CALLS = [
    ["/web/dataset/call_kw", "method"],
    ["/web/dataset/call_button", "button"],
];
// The errors Odoo raises to tell the person no; any other is a fault, not a refusal.
const REFUSALS = new Set([
    "odoo.exceptions.UserError",
    "odoo.exceptions.ValidationError",
    "odoo.exceptions.AccessError",
    "odoo.exceptions.MissingError",
    "odoo.exceptions.AccessDenied",
    "odoo.exceptions.RedirectWarning",
]);

/**
 * Follow what the page asks of the server.
 * `asked(id, {kind, model, name})` when a method or a button is called;
 * `answered(id, outcome)` when its answer comes: "done", "refused", or
 * null when it says nothing of the gesture (a fault, a connection lost).
 */
export function followCalls(asked, answered) {
    rpcBus.addEventListener("RPC:REQUEST", ({ detail }) => {
        const url = detail.url || "";
        const params = detail.data?.params;
        const kind = CALLS.find(([start]) => url.startsWith(start))?.[1];
        if (kind && typeof params?.model === "string" && typeof params?.method === "string") {
            asked(detail.data.id, { kind, model: params.model, name: params.method });
        }
    });
    rpcBus.addEventListener("RPC:RESPONSE", ({ detail }) => {
        const error = detail.error;
        const outcome = !error ? "done" : REFUSALS.has(error.exceptionName) ? "refused" : null;
        answered(detail.data?.id, outcome);
    });
}

/** The event the web client sends on `env.bus` once a screen is drawn. */
export const SCREEN_SHOWN = "ACTION_MANAGER:UI-UPDATED";

/**
 * The window the web client shows, by the name Odoo gives it: the external
 * identifier of its action, or the tag of a client action. Null when it has
 * neither (an action made on the fly).
 */
export function shownWindow(action) {
    try {
        const shown = action.currentController?.action;
        return shown?.xml_id || (shown?.type === "ir.actions.client" && shown.tag) || null;
    } catch {
        return null;
    }
}

/** Hand something over while the page is leaving: a request the browser sends on its own. */
export function sendLeaving(url, params) {
    const body = JSON.stringify({ jsonrpc: "2.0", method: "call", params });
    return navigator.sendBeacon(url, new Blob([body], { type: "application/json" }));
}

/** Call `then` each time the page stops being shown: another tab, the window reduced, the page leaving. */
export function onHidden(then) {
    document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "hidden") {
            then();
        }
    });
}
