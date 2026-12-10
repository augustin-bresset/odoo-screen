/**
 * Remarking: a mode of pointing (see screen_point), and its state, shared by
 * the systray button, the panel and the overlay: what "Go there" shows, and
 * how many answers wait. Sending and reading go through here.
 *
 * Whether the mode is on, what is pointed at and whether the panel is open
 * are in the state of the service `screen_point`.
 */

import { RESTORE, shows } from "@screen_point/context";
import { findSpot, openTabOf } from "@screen_point/find";
import { ELEMENT_WORDS, worded } from "@screen_point/words";
import { _t } from "@web/core/l10n/translation";
import { addAction, browser, defineService, SCREEN_SHOWN, sharedState } from "./odoo";
import { RemarkPanel } from "./remark_panel";
import { valuesShown } from "./values";

export const MODE = "screen_remark"; // the name of the mode of remarking
const ASK_EVERY = 10 * 60 * 1000; // how often the count of answers is asked again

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

defineService(
    MODE,
    ["screen_point", "orm", "bus_service", "notification"],
    (env, { screen_point: pointing, orm, bus_service, notification }) => {
        const state = sharedState({
            shown: null, // what "Go there" shows: {spot, zone, dot, label, kind, note, where}
            unread: 0,
            unseen: null, // for those who answer: how many remarks wait, not seen yet (null: not one of them)
            justSent: false,
        });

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

        pointing.add({
            name: MODE,
            hint: _t("Point at what troubles you, then click it, or drag around it."),
            here: _t("Remark here"),
            word: _t("Remark"),
            icon: "my_location",
            toggle: ".o_screen_remark_toggle",
            Panel: RemarkPanel,
            onStart() {
                state.shown = null;
                state.justSent = false;
            },
            onOpen(zone) {
                values = readValues(zone);
            },
            onStop() {
                values = "";
            },
        });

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
                if (pointing.state.mode) {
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
            /** Whether the mode of remarking is the one that is on. */
            get on() {
                return pointing.state.mode === MODE;
            },
            toggle() {
                pointing.toggle(MODE);
            },
            async send({ text, blocking }) {
                const said = { ...pointing.state.panel.place, text: text || false, blocking: !!blocking };
                if (values) {
                    said.screen_values = values;
                }
                await orm.create("screen.remark", [said]);
                pointing.stop();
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
        // A change of screen ends what "Go there" shows: what was pointed at is gone.
        env.bus.addEventListener(SCREEN_SHOWN, () => {
            if (state.shown && state.shown.where !== here()) {
                state.shown = null;
            }
            seekPending();
        });
        return remarks;
    }
);

// "Go there" on the screen of those who answer: the server gives the spot of the remark.
addAction("screen_remark.go", (env, action) => {
    env.services.screen_remark.goTo(action.params);
});
