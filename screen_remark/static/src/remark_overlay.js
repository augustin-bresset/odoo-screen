/**
 * The mode of remarking, drawn above the page while it is on: a band that
 * says what to do, an outline that follows what is under the pointer, and
 * the panel. While it is on, nothing a person does with the pointer reaches
 * Odoo: a click on "Confirm" points at it and never confirms.
 */

import { Component, onWillUnmount, useEffect, useRef, useState } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { RemarkPanel } from "./remark_panel";
import { OWN, zoneAt } from "./zone";

// Stopped before Odoo sees them; scrolling (wheel, touchmove) is left alone.
const POINTER_EVENTS = ["pointerdown", "mousedown", "mouseup", "click", "dblclick", "contextmenu", "touchstart", "touchend"];

export const ELEMENT_WORDS = {
    field: _t("field"),
    button: _t("button"),
    column: _t("column"),
    menu: _t("menu"),
    zone: _t("zone"),
    control: _t("control"),
    screen: _t("screen"),
};

export class RemarkOverlay extends Component {
    static template = "screen_remark.Overlay";
    static components = { RemarkPanel };
    static props = {};

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useState(this.remarks.state);
        this.local = useState({ floating: false });
        this.outline = useRef("outline");
        this.words = ELEMENT_WORDS;
        this.pointerType = "mouse";
        this.frame = 0;
        this.lastMove = null;

        useEffect(
            (on) => {
                document.body.classList.toggle("o_screen_remark_on", on);
                if (!on) {
                    return;
                }
                const options = { capture: true };
                const stop = (ev) => this.onPointerEvent(ev);
                const move = (ev) => this.onMove(ev);
                const key = (ev) => this.onKey(ev);
                for (const type of POINTER_EVENTS) {
                    window.addEventListener(type, stop, options);
                }
                window.addEventListener("pointermove", move, options);
                window.addEventListener("keydown", key, options);
                this.follow();
                return () => {
                    for (const type of POINTER_EVENTS) {
                        window.removeEventListener(type, stop, options);
                    }
                    window.removeEventListener("pointermove", move, options);
                    window.removeEventListener("keydown", key, options);
                    cancelAnimationFrame(this.frame);
                    document.body.classList.remove("o_screen_remark_on");
                };
            },
            () => [this.state.on]
        );

        // The systray cannot be reached on a screen shown full (no navbar), nor while a dialog
        // covers the page: the overlay then offers its own button.
        const look = () => {
            this.local.floating = !document.querySelector(".o_main_navbar") || !!document.querySelector(".o_dialog");
        };
        const every = setInterval(look, 400);
        onWillUnmount(() => clearInterval(every));
        setTimeout(look, 0);
    }

    // --- The pointer ---------------------------------------------------------

    onPointerEvent(ev) {
        if (ev.target.closest?.(OWN)) {
            return; // the module's own band, tag and panel work as usual
        }
        if (ev.type === "pointerdown") {
            this.pointerType = ev.pointerType || "mouse";
        }
        ev.stopImmediatePropagation();
        if (!ev.type.startsWith("touch")) {
            ev.preventDefault(); // a touch is not prevented, so that the page still scrolls
        }
        if (ev.type !== "click") {
            return;
        }
        const zone = zoneAt(ev.clientX, ev.clientY);
        if (!zone) {
            return;
        }
        if (this.pointerType === "mouse") {
            this.remarks.open(zone);
        } else {
            // by touch: a first tap shows what would be pointed at; the tag opens the panel
            this.remarks.point(zone);
            this.state.armed = true;
        }
    }

    onMove(ev) {
        if (ev.pointerType && ev.pointerType !== "mouse") {
            return;
        }
        this.lastMove = [ev.clientX, ev.clientY];
    }

    onKey(ev) {
        if (ev.key === "Escape") {
            ev.stopImmediatePropagation();
            ev.preventDefault();
            this.state.panel ? this.remarks.close() : this.remarks.stop();
            return;
        }
        if ((ev.key === "Enter" || ev.key === " ") && !ev.target.closest?.(OWN)) {
            ev.stopImmediatePropagation();
            ev.preventDefault(); // a focused button of the page is not pressed
        }
    }

    // --- The outline ---------------------------------------------------------

    /** On every frame: what is under the pointer, and the outline on its rectangle (the page may scroll or redraw). */
    follow() {
        this.frame = requestAnimationFrame(() => this.follow());
        if (this.lastMove && !this.state.panel && !this.state.armed) {
            const [x, y] = this.lastMove;
            this.lastMove = null;
            const zone = zoneAt(x, y);
            if (zone?.el !== this.state.zone?.el) {
                this.remarks.point(zone);
            }
        }
        const zone = this.state.zone;
        const box = this.outline.el;
        if (!box) {
            return;
        }
        if (!zone || !zone.el.isConnected) {
            box.style.display = "none";
            return;
        }
        const r = zone.el.getBoundingClientRect();
        Object.assign(box.style, {
            display: "block",
            left: `${r.left - 3}px`,
            top: `${r.top - 3}px`,
            width: `${r.width + 6}px`,
            height: `${r.height + 6}px`,
        });
        box.classList.toggle("o_tag_inside", r.top < 34);
    }

    openFromTag() {
        this.remarks.open();
    }
}

registry.category("main_components").add("ScreenRemarkOverlay", { Component: RemarkOverlay });
