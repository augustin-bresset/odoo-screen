/**
 * The state of remarking, shared by the systray button and the overlay:
 * whether the mode is on, what is pointed at, whether the panel is open,
 * and how many answers wait. Sending and reading go through here.
 */

import { _t } from "@web/core/l10n/translation";
import { clickOn } from "./click";
import { RESTORE, shows } from "./context";
import { findSpot, openTabOf } from "./find";
import { browser, registry, SCREEN_SHOWN, sharedState, shownNow } from "./odoo";
import { placeOf } from "./place";
import { valuesShown } from "./values";
import { ELEMENT_WORDS, worded } from "./words";
import { forget } from "./zone";

const ASK_EVERY = 10 * 60 * 1000; // how often the count of answers is asked again
const CLICKED_KEEPS_ON = 10 * 1000; // ms during which a screen opened by "Click" keeps the mode on

// "Go there": what to show, kept while the screen is opened again (the page is loaded anew).
const GO = "screen_remark:go";
const LOOK_EVERY = 150; // ms between two looks for the thing, while the screen is drawn
const SETTLE = 1500; // ms after which a thing found with something else around it is shown all the same
const GIVE_UP = 5000; // ms after which the thing is said not to be there
const COME_BACK = 20000; // ms given to the screen to show again what it showed (it loads a record)
const UNLOADED = 3000; // ms after which the thing is looked for, if the screen never says it is drawn

function here() {
    return window.location.pathname + window.location.search;
}

/** What "Go there" left to show on this screen, once: `{url, element, field, label, within, dialog, at_x, at_y}`. */
function leftToShow() {
    try {
        const spot = JSON.parse(browser.sessionStorage.getItem(GO) || "null");
        browser.sessionStorage.removeItem(GO);
        return spot && typeof spot === "object" && spot.element ? spot : null;
    } catch {
        return null; // nothing kept in this tab: the screen opens, without its spot
    }
}

/** The note said with a spot: why it is not shown, or what it does not tell. */
function noteOf(spot, found) {
    if (spot.dialog && !found) {
        return _t("This was pointed at in the dialog %(dialog)s: open it to see where.", { dialog: spot.dialog });
    }
    if (!found) {
        const what = spot.label || ELEMENT_WORDS[spot.element] || "";
        return _t("%(what)s is not on this screen now: it may show only in some cases.", { what });
    }
    if (found.many) {
        return _t("Which one was pointed at is not kept: here is where they are.");
    }
    return null;
}

/**
 * Whether an address stays on this site once the browser has read it. The
 * browser decides: it drops a tab or a line break, and reads two slashes,
 * or a slash and a backslash, as the start of another site.
 */
function staysHere(url) {
    try {
        return new URL(url, window.location.origin).origin === window.location.origin;
    } catch {
        return false;
    }
}

export const screenRemarkService = {
    dependencies: ["orm", "action", "menu", "bus_service", "notification"],
    start(env, { orm, action, menu, bus_service, notification }) {
        const state = sharedState({
            on: false,
            zone: null, // what is pointed at: {el, also, element, name, label, within, hit}; hit: {el, x, y} clicked
            armed: false, // by touch: the zone is chosen, the panel not open yet
            panel: null, // {place, screenName, key} while the panel is open
            shown: null, // what "Go there" shows: {spot, zone, dot, label, kind, note, where}
            unread: 0,
            unseen: null, // for those who answer: how many remarks wait, not seen yet (null: not one of them)
            justSent: false,
        });

        let clickedAt = 0; // when "Click" gave the page its click
        let values = ""; // what the page showed when the panel opened

        /** The values on the page now; a remark is made all the same without them. */
        function readValues(zone) {
            try {
                return valuesShown(zone);
            } catch (error) {
                console.warn("screen_remark: the values of the screen were not read", error);
                return "";
            }
        }

        function clear() {
            values = "";
            state.zone = null;
            state.armed = false;
            state.panel = null;
        }

        /** Show where `spot` points, as it was found (null: not found); `note` when there is a reason to say. */
        function show(spot, found, note) {
            // what the screen did not take is not left for a later opening of it
            try {
                browser.sessionStorage.removeItem(RESTORE);
            } catch {
                // nothing kept in this tab
            }
            const zone = found ? worded(found.zone) : null;
            if (zone) {
                const r = zone.el.getBoundingClientRect();
                if (r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth) {
                    zone.el.scrollIntoView({ block: "center", inline: "nearest" });
                }
            }
            // a column is shown by its header, a line is not kept: the point would be beside the click
            const clicked =
                found && !found.many && !zone.area && spot.element !== "column" && (spot.at_x || spot.at_y);
            state.shown = {
                spot,
                zone,
                dot: clicked ? { x: spot.at_x, y: spot.at_y } : null,
                label: zone?.label || spot.label || null,
                kind: ELEMENT_WORDS[zone?.area ? "area" : spot.element] || "",
                note: note || noteOf(spot, found),
                where: here(),
            };
        }

        /** Look for the thing `spot` points at, while the screen is drawn: the tab it is in opened first. */
        function seek(spot) {
            let began = Date.now();
            let back = !spot.screen_state; // whether the screen shows again what it showed
            const opened = new Set();
            let best = null;
            const look = () => {
                if (state.on) {
                    return; // a remark is being made: the spot would be in the way
                }
                if (!back) {
                    if (shows(spot.screen_state)) {
                        back = true;
                        began = Date.now();
                    } else if (Date.now() - began < COME_BACK) {
                        return browser.setTimeout(look, LOOK_EVERY);
                    } else {
                        // nothing is outlined: the thing found now could be another record's
                        const note = _t("The screen did not come back to what it showed then: %(context)s", {
                            context: spot.screen_context || "",
                        });
                        return show(spot, null, note);
                    }
                }
                if (openTabOf(spot, opened)) {
                    return browser.setTimeout(look, LOOK_EVERY);
                }
                const found = findSpot(spot);
                if (found?.exact) {
                    return show(spot, found);
                }
                best = found || best;
                if (Date.now() - began >= (best ? SETTLE : GIVE_UP)) {
                    return show(spot, best);
                }
                browser.setTimeout(look, LOOK_EVERY);
            };
            look();
        }

        let pending = leftToShow();
        function seekPending() {
            if (pending) {
                const spot = pending;
                pending = null;
                seek(spot);
            }
        }
        if (pending) {
            browser.setTimeout(seekPending, UNLOADED);
        }

        const remarks = {
            state,
            start() {
                clear();
                state.shown = null;
                state.justSent = false;
                state.on = true;
            },
            stop() {
                clear();
                clickedAt = 0;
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
                values = readValues(state.zone); // before the panel covers the page
                state.panel = placeOf(shownNow({ action, menu }), state.zone);
            },
            close() {
                if (state.panel && state.zone?.area) {
                    state.zone = null; // an area is drawn again, not pointed at again
                }
                state.panel = null;
                state.armed = false;
            },
            /**
             * Whether what was pointed at can be given its click: an element was clicked. Also where it
             * has no name and is said as the screen or the window: a line of a table a suite draws, an
             * item of a list, may open on a click, and the page does not tell which does.
             */
            canClick() {
                return !!state.zone?.hit?.el?.isConnected;
            },
            /**
             * "Click": the remark is left (what was typed stays a draft of its place), and the element
             * that was under the pointer gets the click, as without the mode; the mode stays on.
             */
            clickThrough() {
                if (!remarks.canClick()) {
                    return;
                }
                const { el, x, y } = state.zone.hit;
                clear();
                clickedAt = Date.now();
                // once this click on the panel is over, so that the page sees only the one it is given
                browser.setTimeout(() => {
                    if (state.on && el.isConnected) {
                        clickOn(el, x, y);
                        forget(); // the page may have drawn something new
                    }
                }, 0);
            },
            async send({ text, blocking }) {
                const said = { ...state.panel.place, text: text || false, blocking: !!blocking };
                if (values) {
                    said.screen_values = values;
                }
                await orm.create("screen.remark", [said]);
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
            async countUnseen() {
                try {
                    state.unseen = await orm.silent.call("screen.remark", "unseen_count", []);
                } catch {
                    // the count is a convenience: the bus or the next look sets it
                }
            },
            mine() {
                return orm.call("screen.remark", "mine", []);
            },
            read(ids) {
                return ids.length ? orm.call("screen.remark", "action_read", [ids]) : Promise.resolve(true);
            },
            /** Open the screen of a remark, and show on it where the remark points (its `spot`, see `_spot`). */
            goTo(spot) {
                // "Go there" never leads elsewhere, whatever the remark holds
                if (!spot?.url || !staysHere(spot.url)) {
                    return;
                }
                try {
                    browser.sessionStorage.setItem(GO, JSON.stringify(spot));
                    // for the screen itself, which reads it as it is set up
                    if (spot.screen_state) {
                        browser.sessionStorage.setItem(RESTORE, JSON.stringify(spot.screen_state));
                    } else {
                        browser.sessionStorage.removeItem(RESTORE);
                    }
                } catch {
                    // the screen opens all the same, without its spot
                }
                window.location.assign(spot.url);
            },
            /** The thing shown, found again: the screen drew it anew. */
            findAgain() {
                const found = state.shown && findSpot(state.shown.spot);
                if (found) {
                    state.shown.zone = worded(found.zone);
                }
            },
            hide() {
                state.shown = null;
            },
        };

        remarks.count();
        remarks.countUnseen();
        browser.setInterval(() => {
            remarks.count();
            remarks.countUnseen();
        }, ASK_EVERY);
        // The server tells those who answer, live, how many remarks wait and which are new.
        bus_service.subscribe("screen_remark/unseen", ({ count, remarks: fresh }) => {
            state.unseen = count;
            for (const r of fresh || []) {
                notification.add(r.text ? `${r.label}: ${r.text}` : r.label, {
                    title: _t("New remark from %(author)s", { author: r.author }),
                    type: "info",
                });
            }
        });
        // A change of screen ends the mode, and what "Go there" shows: what was pointed at is gone.
        env.bus.addEventListener(SCREEN_SHOWN, () => {
            if (state.on && !state.panel) {
                // a screen opened by "Click" is where the person goes on remarking
                if (Date.now() - clickedAt < CLICKED_KEEPS_ON) {
                    forget();
                } else {
                    remarks.stop();
                }
            }
            if (state.shown && state.shown.where !== here()) {
                state.shown = null;
            }
            seekPending();
        });
        return remarks;
    },
};

registry.category("services").add("screen_remark", screenRemarkService);

// "Go there" on the screen of those who answer: the server gives the spot of the remark.
registry.category("actions").add("screen_remark.go", (env, action) => {
    env.services.screen_remark.goTo(action.params);
});
