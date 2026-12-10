/**
 * Pointing, shared by the modes built on it: which mode is on, what is
 * pointed at, whether the panel of the mode is open. A module offers a mode
 * with `add` (its own button, its own panel, its own words) and knows no
 * other; one mode is on at a time: turning one on turns the other off.
 *
 * A mode is `{name, hint, here, word, icon, toggle, Panel, areas, onStart,
 * onOpen, onStop}`:
 *
 * - `name`: of the module (`screen_remark`). What is drawn while the mode is
 *   on carries its classes (`o_<name>_band`, `o_<name>_outline`...; on the
 *   body, `o_<name>_on`), by which the module gives it its colour;
 * - `hint`: the words of the band at the top; `here`: of the button of the
 *   tag, by touch;
 * - `word`, `icon`, `toggle`: the button floated above the page while the
 *   mode's own button (the selector `toggle`) cannot be reached;
 * - `Panel`: the component drawn once a thing is chosen, without props: it
 *   reads `state.zone` and `state.panel` here;
 * - `areas`: false when a press that moves draws no area;
 * - `onStart()`, `onStop()`: the mode was turned on, off; `onOpen(zone)`: a
 *   thing was chosen, the panel is about to cover the page.
 */

import { clickOn } from "./click";
import { browser, defineService, SCREEN_SHOWN, sharedState, shownNow } from "./odoo";
import { placeOf } from "./place";
import { worded } from "./words";
import { forget } from "./zone";

const CLICKED_KEEPS_ON = 10 * 1000; // ms during which a screen opened by "Click" keeps the mode on

defineService("screen_point", ["action", "menu"], (env, { action, menu }) => {
    const modes = new Map();
    const state = sharedState({
        mode: null, // the name of the mode that is on; null when none is
        modes: [], // the names of the modes offered, in the order they were added
        zone: null, // what is pointed at: {el, also, element, name, label, within, hit}; hit: {el, x, y} clicked
        armed: false, // by touch: the zone is chosen, the panel not open yet
        panel: null, // {place, screenName, key} while the panel is open
    });

    let clickedAt = 0; // when "Click" gave the page its click

    function clear() {
        state.zone = null;
        state.armed = false;
        state.panel = null;
    }

    const pointing = {
        state,
        add(mode) {
            modes.set(mode.name, mode);
            if (!state.modes.includes(mode.name)) {
                state.modes.push(mode.name);
            }
        },
        /** The mode of this name, as it was added. */
        modeOf(name) {
            return modes.get(name) || null;
        },
        /** The mode that is on, or null. */
        current() {
            return modes.get(state.mode) || null;
        },
        start(name) {
            if (!modes.has(name)) {
                return;
            }
            if (state.mode) {
                pointing.stop(); // one mode at a time
            }
            clear();
            modes.get(name).onStart?.();
            state.mode = name;
        },
        stop() {
            const mode = pointing.current();
            clear();
            clickedAt = 0;
            state.mode = null;
            mode?.onStop?.();
        },
        toggle(name) {
            state.mode === name ? pointing.stop() : pointing.start(name);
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
            pointing.current()?.onOpen?.(state.zone); // before the panel covers the page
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
         * "Click": the panel is left, and the element that was under the pointer gets the click, as
         * without the mode; the mode stays on.
         */
        clickThrough() {
            if (!pointing.canClick()) {
                return;
            }
            const { el, x, y } = state.zone.hit;
            clear();
            clickedAt = Date.now();
            // once this click on the panel is over, so that the page sees only the one it is given
            browser.setTimeout(() => {
                if (state.mode && el.isConnected) {
                    clickOn(el, x, y);
                    forget(); // the page may have drawn something new
                }
            }, 0);
        },
    };

    // A change of screen ends the mode: what was pointed at is gone.
    env.bus.addEventListener(SCREEN_SHOWN, () => {
        if (state.mode && !state.panel) {
            // a screen opened by "Click" is where the person goes on pointing
            if (Date.now() - clickedAt < CLICKED_KEEPS_ON) {
                forget();
            } else {
                pointing.stop();
            }
        }
    });
    return pointing;
});
