/**
 * A click given to the page while the mode of remarking is on, as a person
 * gives it: the events of a real click, on the element that was under the
 * pointer, at the same point. The mode lets these events through (see
 * `passes`) and stops every other one.
 */

// What a mousedown focuses, as the browser does: the control, the link, what can take the focus.
const FOCUSABLE = "input, select, textarea, button, a[href], [tabindex], [contenteditable=''], [contenteditable='true']";

const GIVEN = new WeakSet();

/** Whether `ev` is one of the events of a click given by `clickOn`: the page must receive it. */
export function passes(ev) {
    return GIVEN.has(ev);
}

/**
 * The events a real click of the left button gives, in their order, on `el`
 * at (x, y): pointerdown, mousedown, the focus, pointerup, mouseup, click.
 * As in a browser, a pointerdown prevented keeps back mousedown and mouseup,
 * not the click; a mousedown prevented keeps back the focus.
 */
export function clickOn(el, x, y) {
    const base = { bubbles: true, cancelable: true, composed: true, view: window, clientX: x, clientY: y, button: 0 };
    const pointer = { pointerId: 1, pointerType: "mouse", isPrimary: true };
    const give = (Type, type, more) => {
        const ev = new Type(type, { ...base, ...more });
        GIVEN.add(ev);
        return el.dispatchEvent(ev); // false when the page prevented it
    };
    const mouse = give(PointerEvent, "pointerdown", { ...pointer, buttons: 1 });
    if (mouse && give(MouseEvent, "mousedown", { buttons: 1, detail: 1 })) {
        const focusable = el.closest(FOCUSABLE);
        if (focusable && !focusable.disabled) {
            focusable.focus();
        } else {
            document.activeElement?.blur?.();
        }
    }
    give(PointerEvent, "pointerup", { ...pointer, buttons: 0 });
    if (mouse) {
        give(MouseEvent, "mouseup", { detail: 1 });
    }
    give(MouseEvent, "click", { detail: 1 });
}
