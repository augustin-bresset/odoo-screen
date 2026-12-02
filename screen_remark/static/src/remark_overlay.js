/**
 * The mode of remarking, drawn above the page while it is on: a band that
 * says what to do, an outline that follows what is under the pointer, and
 * the panel. While it is on, nothing a person does with the pointer reaches
 * Odoo: a click on "Confirm" points at it and never confirms, unless the
 * person asks for it with "Click" in the panel.
 *
 * With a mouse, a press that moves before it is released draws an area, from
 * where it was pressed to where it is let go; one that does not is a click.
 */

import { passes } from "./click";
import {
    Component,
    onWillUnmount,
    registry,
    useEffectOn,
    useElement,
    useOwnState,
    useService,
    useSharedState,
} from "./odoo";
import { RemarkPanel } from "./remark_panel";
import { RemarkSpot } from "./remark_spot";
import { ELEMENT_WORDS } from "./words";
import { areaAt, forget, OWN, rectOf, zoneAt } from "./zone";

// Stopped before Odoo sees them; scrolling (wheel, touchmove) is left alone.
const POINTER_EVENTS = [
    "pointerdown",
    "pointerup",
    "mousedown",
    "mouseup",
    "click",
    "dblclick",
    "contextmenu",
    "dragstart",
    "touchstart",
    "touchend",
];
const DRAG_FROM = 6; // pixels: a press moved less than this is a click

/** Whether a click on the middle of `el` reaches it: it is drawn, on the screen, and nothing covers it. */
function reachable(el) {
    const r = el?.getBoundingClientRect();
    if (!r || !r.width || !r.height) {
        return false;
    }
    const x = r.left + r.width / 2;
    const y = r.top + r.height / 2;
    if (x < 0 || y < 0 || x > window.innerWidth || y > window.innerHeight) {
        return false;
    }
    const hit = document.elementFromPoint(x, y);
    return !!hit && (el.contains(hit) || !!hit.closest(OWN)); // the module's own band may pass over it
}

export class RemarkOverlay extends Component {
    static template = "screen_remark.Overlay";
    static components = { RemarkPanel, RemarkSpot };

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useSharedState(this.remarks.state);
        this.local = useOwnState({ floating: false });
        this.outline = useElement("outline");
        this.rubber = useElement("rubber");
        this.press = null; // the press of the mouse on the page: {x, y, dragging}
        this.dragged = false; // the click that ends a drag is not a click
        this.words = ELEMENT_WORDS;
        this.pointerType = "mouse";
        this.frame = 0;
        this.lastMove = null;

        useEffectOn(
            (on) => {
                document.body.classList.toggle("o_screen_remark_on", on);
                if (!on) {
                    return;
                }
                forget(); // what was measured on the screen before may have moved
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
                    this.endPress();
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

        // The systray cannot be reached on a screen shown full (no navbar), nor while a window covers
        // it (a dialog of Odoo, or one a screen draws itself): the overlay then offers its own button.
        const look = () => {
            this.local.floating = !reachable(document.querySelector(".o_screen_remark_toggle"));
        };
        const every = setInterval(look, 400);
        onWillUnmount(() => clearInterval(every));
        setTimeout(look, 0);
    }

    // --- The pointer ---------------------------------------------------------

    onPointerEvent(ev) {
        if (passes(ev) || ev.target.closest?.(OWN)) {
            return; // a click given with "Click", and the module's own band, tag and panel, work as usual
        }
        if (ev.type === "pointerdown") {
            this.pointerType = ev.pointerType || "mouse";
            this.dragged = false;
            this.press =
                this.pointerType === "mouse" && ev.button === 0 ? { x: ev.clientX, y: ev.clientY, dragging: false } : null;
        }
        ev.stopImmediatePropagation();
        if (!ev.type.startsWith("touch")) {
            ev.preventDefault(); // a touch is not prevented, so that the page still scrolls
        }
        if (ev.type === "pointerup" && this.press) {
            const press = this.press;
            this.endPress();
            if (press.dragging) {
                const area = areaAt(press, { x: ev.clientX, y: ev.clientY });
                if (area) {
                    this.remarks.open(area);
                }
            }
        }
        if (ev.type !== "click" || this.dragged) {
            return;
        }
        const found = zoneAt(ev.clientX, ev.clientY);
        if (!found) {
            return;
        }
        // the exact element under the pointer, and where: "Click" gives it the click
        const zone = { ...found, hit: { el: ev.target, x: ev.clientX, y: ev.clientY } };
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
        const press = this.press;
        if (!press) {
            return;
        }
        if (!(ev.buttons & 1)) {
            this.endPress(); // let go where the page was not told (outside the browser)
            return;
        }
        if (!press.dragging && Math.hypot(ev.clientX - press.x, ev.clientY - press.y) < DRAG_FROM) {
            return;
        }
        if (!press.dragging) {
            press.dragging = this.dragged = true;
            this.remarks.close();
            this.remarks.point(null);
        }
        const box = this.rubber();
        if (box) {
            Object.assign(box.style, {
                display: "block",
                left: `${Math.min(press.x, ev.clientX)}px`,
                top: `${Math.min(press.y, ev.clientY)}px`,
                width: `${Math.abs(ev.clientX - press.x)}px`,
                height: `${Math.abs(ev.clientY - press.y)}px`,
            });
        }
    }

    endPress() {
        this.press = null;
        const box = this.rubber();
        if (box) {
            box.style.display = "none";
        }
    }

    onKey(ev) {
        if (ev.key === "Escape") {
            ev.stopImmediatePropagation();
            ev.preventDefault();
            if (this.press?.dragging) {
                this.endPress(); // the area being drawn only
                return;
            }
            this.state.panel ? this.remarks.close() : this.remarks.stop();
            return;
        }
        // A field of the page may still hold the cursor: nothing is typed into it, a focused button
        // is not pressed. Shortcuts (with Ctrl, Meta or Alt) and the keys that move are left alone.
        const writes = ev.key.length === 1 || ["Enter", "Backspace", "Delete"].includes(ev.key);
        if (writes && !ev.ctrlKey && !ev.metaKey && !ev.altKey && !ev.target.closest?.(OWN)) {
            ev.stopImmediatePropagation();
            ev.preventDefault();
        }
    }

    // --- The outline ---------------------------------------------------------

    /** On every frame: what is under the pointer, and the outline on its rectangle (the page may scroll or redraw). */
    follow() {
        this.frame = requestAnimationFrame(() => this.follow());
        if (this.lastMove && !this.state.panel && !this.state.armed && !this.press?.dragging) {
            const [x, y] = this.lastMove;
            this.lastMove = null;
            const zone = zoneAt(x, y);
            if (zone?.el !== this.state.zone?.el || this.state.zone?.area) {
                this.remarks.point(zone);
            }
        }
        const zone = this.state.zone;
        const box = this.outline();
        if (!box) {
            return;
        }
        if (!zone || !zone.el.isConnected) {
            box.style.display = "none";
            return;
        }
        const r = rectOf(zone); // the thing, and its label when it is drawn apart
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
