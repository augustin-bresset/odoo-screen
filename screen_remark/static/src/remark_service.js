/**
 * The state of remarking, shared by the systray button and the overlay:
 * whether the mode is on, what is pointed at, whether the panel is open,
 * and how many answers wait. Sending and reading go through here.
 */

import { reactive } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { registry } from "@web/core/registry";
import { placeOf } from "./place";

const ASK_EVERY = 10 * 60 * 1000; // how often the count of answers is asked again

export const screenRemarkService = {
    dependencies: ["orm", "action", "menu"],
    start(env, { orm, action, menu }) {
        const state = reactive({
            on: false,
            zone: null, // what is pointed at: {el, element, name, label}
            armed: false, // by touch: the zone is chosen, the panel not open yet
            panel: null, // {place, screenName} while the panel is open
            unread: 0,
            justSent: false,
        });

        function clear() {
            state.zone = null;
            state.armed = false;
            state.panel = null;
        }

        const remarks = {
            state,
            start() {
                clear();
                state.justSent = false;
                state.on = true;
            },
            stop() {
                clear();
                state.on = false;
            },
            toggle() {
                state.on ? remarks.stop() : remarks.start();
            },
            point(zone) {
                state.zone = zone;
                state.armed = false;
            },
            open(zone = state.zone) {
                if (!zone) {
                    return;
                }
                state.zone = zone;
                state.armed = false;
                state.panel = placeOf({ action, menu }, zone);
            },
            close() {
                state.panel = null;
                state.armed = false;
            },
            async send({ text, blocking }) {
                const values = { ...state.panel.place, text: text || false, blocking: !!blocking };
                await orm.create("screen.remark", [values]);
                remarks.stop();
                state.justSent = true;
                browser.setTimeout(() => (state.justSent = false), 3000);
                await remarks.count();
            },
            async count() {
                try {
                    state.unread = await orm.silent.call("screen.remark", "unread_count", []);
                } catch {
                    // the count is a convenience: it is asked again later
                }
            },
            mine() {
                return orm.call("screen.remark", "mine", []);
            },
            read(ids) {
                return ids.length ? orm.call("screen.remark", "action_read", [ids]) : Promise.resolve(true);
            },
        };

        remarks.count();
        browser.setInterval(() => remarks.count(), ASK_EVERY);
        // A change of screen ends the mode: what was pointed at is gone.
        env.bus.addEventListener("ACTION_MANAGER:UI-UPDATED", () => {
            if (state.on && !state.panel) {
                remarks.stop();
            }
        });
        return remarks;
    },
};

registry.category("services").add("screen_remark", screenRemarkService);
