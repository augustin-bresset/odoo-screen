/**
 * Where a remark points, shown on its screen after "Go there": the same
 * outline as the mode of remarking, a point where the click was, and a
 * note when the thing cannot be shown. Nothing of the page is stopped: the
 * outline lets the pointer through.
 */

import { rectOf } from "@screen_point/zone";
import { Component, onWillUnmount, useEffectOn, useElement, useService, useSharedState } from "./odoo";

const DOT = 14; // pixels, the width of the point
// pixels: on a smaller thing the outline says enough, and the point would hide its words
const DOT_FROM = { width: 4 * DOT, height: 3 * DOT };
const FIND_AGAIN_EVERY = 500; // ms: a screen drawn anew has a new element for the same thing

export class RemarkSpot extends Component {
    static template = "screen_remark.Spot";

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useSharedState(this.remarks.state);
        this.box = useElement("box");
        this.dot = useElement("dot");
        this.frame = 0;
        this.lookedAgain = 0;

        useEffectOn(
            () => {
                const key = (ev) => {
                    if (ev.key === "Escape") {
                        this.close();
                    }
                };
                // before the page, which may keep Escape for itself; the key still reaches it
                window.addEventListener("keydown", key, { capture: true });
                this.follow();
                return () => window.removeEventListener("keydown", key, { capture: true });
            },
            () => []
        );
        onWillUnmount(() => cancelAnimationFrame(this.frame));
    }

    get shown() {
        return this.state.shown;
    }

    /** On every frame: the outline on the thing's rectangle, the point in it (the page may scroll or redraw). */
    follow() {
        this.frame = requestAnimationFrame(() => this.follow());
        const shown = this.state.shown;
        const box = this.box();
        if (!shown?.zone || !box) {
            return;
        }
        if (!shown.zone.el.isConnected) {
            box.style.display = "none";
            if (Date.now() - this.lookedAgain > FIND_AGAIN_EVERY) {
                this.lookedAgain = Date.now();
                this.remarks.findAgain();
            }
            return;
        }
        const r = rectOf(shown.zone);
        Object.assign(box.style, {
            display: "block",
            left: `${r.left - 3}px`,
            top: `${r.top - 3}px`,
            width: `${r.width + 6}px`,
            height: `${r.height + 6}px`,
        });
        box.classList.toggle("o_tag_inside", r.top < 34);
        const dot = this.dot();
        if (dot && shown.dot) {
            dot.style.display = r.width >= DOT_FROM.width && r.height >= DOT_FROM.height ? "block" : "none";
            // inside the outline, which starts 3 pixels before the thing (its border is 2 pixels)
            dot.style.left = `${1 + shown.dot.x * r.width - DOT / 2}px`;
            dot.style.top = `${1 + shown.dot.y * r.height - DOT / 2}px`;
        }
    }

    close() {
        this.remarks.hide();
    }
}
