/**
 * The state of remarking, shared by the systray button and the overlay:
 * whether the mode is on, what is pointed at, whether the panel is open,
 * and how many answers wait. Sending and reading go through here.
 */

import { browser, registry, SCREEN_SHOWN, sharedState, shownNow } from "./odoo";
import { placeOf } from "./place";
import { worded } from "./words";

const ASK_EVERY = 10 * 60 * 1000; // how often the count of answers is asked again

export const screenRemarkService = {
    dependencies: ["orm", "action", "menu"],
    start(env, { orm, action, menu }) {
        const state = sharedState({
            on: false,
            zone: null, // what is pointed at: {el, also, element, name, label, within}
            armed: false, // by touch: the zone is chosen, the panel not open yet
            panel: null, // {place, screenName, key} while the panel is open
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
            /** `zone` as zoneAt found it, or null: kept with the module's words where the page gives none. */
            point(zone) {
                state.zone = worded(zone);
                state.armed = false;
            },
            /** The panel, on `zone` as zoneAt found it; on what is pointed at when none is given. */
            open(zone) {
                if (zone) {
                    state.zone = worded(zone);
                }
                if (!state.zone) {
                    return;
                }
                state.armed = false;
                state.panel = placeOf(shownNow({ action, menu }), state.zone);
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
        env.bus.addEventListener(SCREEN_SHOWN, () => {
            if (state.on && !state.panel) {
                remarks.stop();
            }
        });
        return remarks;
    },
};

registry.category("services").add("screen_remark", screenRemarkService);
