/**
 * Counts the gestures of this page and which follows which, and hands the
 * counts over once a minute, and when the page is hidden or leaves. Nothing is kept of
 * a gesture but its name: no record, no value, no hour.
 */

import { ask, browser, followCalls, onHidden, registry, SCREEN_SHOWN, sendLeaving, shownWindow } from "./odoo";

const HAND_OVER_EVERY = 60 * 1000;
const MOST_KEPT = 2000; // pairs kept while the server does not answer; beyond, the counts of this page are dropped
const MOST_WAITING = 200; // calls whose answer is awaited; beyond, the oldest is forgotten

function keyOf(gesture) {
    return gesture ? `${gesture.kind}|${gesture.model || ""}|${gesture.name}` : "";
}

export function makeCounter(settings, now = () => Date.now()) {
    const declared = new Set(settings.gestures || []);
    const pause = (settings.pause || 30) * 60 * 1000;
    const waiting = new Map(); // a call not answered yet: its gesture and the one before
    let counts = new Map();
    let last = null;
    let lastAt = 0;

    /** The gesture is made now: the one it follows, or null after a pause or at the start. */
    function follows(gesture) {
        const at = now();
        const after = last && at - lastAt <= pause ? last : null;
        last = gesture;
        lastAt = at;
        return after;
    }

    function add(gesture, after, outcome) {
        const key = `${keyOf(gesture)}<${keyOf(after)}`;
        if (!counts.has(key) && counts.size >= MOST_KEPT) {
            return; // more pairs than a page makes in a minute: something loops, nothing more is kept
        }
        const row = counts.get(key) || { ...gesture, after, count: 0, refused: 0 };
        row[outcome === "refused" ? "refused" : "count"] += 1;
        counts.set(key, row);
    }

    return {
        asked(id, gesture) {
            if (gesture.kind === "method" && !declared.has(`${gesture.model}.${gesture.name}`)) {
                return;
            }
            if (waiting.size >= MOST_WAITING) {
                waiting.delete(waiting.keys().next().value);
            }
            waiting.set(id, { gesture, after: follows(gesture) });
        },
        answered(id, outcome) {
            const call = waiting.get(id);
            waiting.delete(id);
            if (call && outcome) {
                add(call.gesture, call.after, outcome);
            }
        },
        opened(window) {
            const gesture = { kind: "action", name: window };
            add(gesture, follows(gesture), "done");
        },
        /** What was counted since the last time, and nothing left behind. */
        take() {
            const taken = [...counts.values()];
            counts = new Map();
            return taken;
        },
        /** Put back what could not be handed over. */
        giveBack(rows) {
            if (counts.size + rows.length > MOST_KEPT) {
                return;
            }
            for (const row of rows) {
                const key = `${keyOf(row)}<${keyOf(row.after)}`;
                const kept = counts.get(key);
                if (kept) {
                    kept.count += row.count;
                    kept.refused += row.refused;
                } else {
                    counts.set(key, row);
                }
            }
        },
    };
}

const MOST_EARLY = 200; // calls kept while the page does not know yet what to count

export const screenUseService = {
    dependencies: ["action"],
    start(env, { action }) {
        // A page that opens on a screen calls its first methods before it
        // knows what to count: they are kept, and counted once it knows.
        let counter = null;
        let early = [];
        const follow = (what) => (id, said) => {
            if (counter) {
                counter[what](id, said);
            } else if (early && early.length < MOST_EARLY) {
                early.push([what, id, said]);
            }
        };
        followCalls(follow("asked"), follow("answered"));

        ask("/screen_use/gestures", {})
            .then((settings) => {
                if (!settings?.enabled) {
                    early = null;
                    return;
                }
                counter = makeCounter(settings);
                for (const [what, id, said] of early) {
                    counter[what](id, said);
                }
                early = null;

                let shown = null;
                const windowShown = () => {
                    const window = shownWindow(action);
                    if (window && window !== shown) {
                        counter.opened(window);
                    }
                    shown = window;
                };
                windowShown(); // the screen may be drawn already
                env.bus.addEventListener(SCREEN_SHOWN, windowShown);

                browser.setInterval(() => {
                    const rows = counter.take();
                    if (rows.length) {
                        ask("/screen_use/note", { counts: rows }).catch(() => counter.giveBack(rows));
                    }
                }, HAND_OVER_EVERY);
                // The page is hidden (another tab, the window reduced) or leaves:
                // it may never come back, so it hands over what it has.
                const handOverLeaving = () => {
                    const rows = counter.take();
                    if (rows.length && !sendLeaving("/screen_use/note", { counts: rows })) {
                        counter.giveBack(rows);
                    }
                };
                browser.addEventListener("pagehide", handOverLeaving);
                onHidden(handOverLeaving);
            })
            .catch(() => {
                early = null; // the module cannot be asked: the page works as without it
            });
    },
};

registry.category("services").add("screen_use", screenUseService);
