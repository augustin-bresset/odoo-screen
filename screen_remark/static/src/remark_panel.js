/**
 * The panel beside what was pointed at: what it is, in words; the person's
 * own words, if they have some; whether it stops them; Send. Nothing to
 * choose from: the author does not sort their remark, whoever reads it does.
 */

import { _t } from "@web/core/l10n/translation";
import { OWN, rectOf } from "@screen_point/zone";
import { browser, Component, onMounted, useElement, useOwnState, useService, useSharedState } from "./odoo";

const WIDTH = 340;
const MAX_TEXT = 2000;

/** Where the panel goes: right of the zone, else left, else below; a sheet at the bottom on a narrow screen. */
export function panelPosition(rect, width = window.innerWidth, height = window.innerHeight) {
    if (width < 600) {
        return { sheet: true };
    }
    const gap = 12;
    const top = Math.max(gap, Math.min(rect.top, height - 360));
    if (rect.right + gap + WIDTH < width) {
        return { left: rect.right + gap, top };
    }
    if (rect.left - gap - WIDTH > 0) {
        return { left: rect.left - gap - WIDTH, top };
    }
    return { left: Math.max(gap, Math.min(rect.left, width - WIDTH - gap)), top: Math.min(rect.bottom + gap, height - 360) };
}

/** What was pointed at, by itself: "The field Weight", "A button", "Queue of lots". */
function thingOf(place) {
    const label = place.label || place.field || "";
    switch (place.element) {
        case "field":
            // a control drawn with no label anywhere is said by what it is
            return label ? _t("The field %(label)s", { label }) : _t("A field");
        case "button":
            return label ? _t("The button %(label)s", { label }) : _t("A button");
        case "column":
            return _t("The column %(label)s", { label });
        case "tab":
            return _t("The tab %(label)s", { label });
        case "menu":
            return _t("The menu %(label)s", { label });
        default:
            return label;
    }
}

/**
 * The sentence that says what was pointed at: the thing, what is around it
 * in the page, and the screen. "The column Amount, in Pieces, on Lots".
 */
export function sentenceOf(place, screenName) {
    const said = pointedOf(place, screenName);
    // what the screen said it showed: "..., on PDP (Model R123 › Labor)"
    return place.screen_context ? _t("%(said)s (%(context)s)", { said, context: place.screen_context }) : said;
}

function pointedOf(place, screenName) {
    const on = place.dialog || screenName || "";
    if (place.to_x || place.to_y) {
        return areaSentence(place, on);
    }
    if (!place.element || place.element === "screen") {
        return _t("This screen: %(on)s", { on: on || place.label || "" });
    }
    let what = thingOf(place);
    if (place.element === "menu") {
        return what;
    }
    if (place.within_label) {
        what = _t("%(what)s, in %(within)s", { what, within: place.within_label });
    }
    return on ? _t("%(what)s, on %(on)s", { what, on }) : what;
}

/** "An area of Queue of lots, on Workshop: Weight, Pieces": the part it is drawn in, and what it holds. */
function areaSentence(place, on) {
    const label = place.element === "screen" ? "" : place.label;
    let what = label ? _t("An area of %(label)s", { label }) : _t("An area");
    if (place.within_label) {
        what = _t("%(what)s, in %(within)s", { what, within: place.within_label });
    }
    const said = on ? _t("%(what)s, on %(on)s", { what, on }) : what;
    return place.covers_label ? _t("%(area)s: %(covers)s", { area: said, covers: place.covers_label }) : said;
}

/** Whether a field of the page holds the cursor: a list it opened closes if the cursor leaves it. */
function pageHoldsCursor() {
    const el = document.activeElement;
    return !!el && !el.closest(OWN) && el.matches("input, select, textarea, [contenteditable=''], [contenteditable='true']");
}

export class RemarkPanel extends Component {
    static template = "screen_remark.Panel";

    setup() {
        this.remarks = useService("screen_remark");
        this.pointing = useService("screen_point");
        this.state = useSharedState(this.pointing.state);
        const { place, screenName, key } = this.state.panel;
        this.place = place;
        this.sentence = sentenceOf(place, screenName);
        this.key = `screen_remark:draft:${key}`; // what is typed is kept for this place, and no other
        const draft = this.readDraft();
        this.local = useOwnState({
            text: draft?.text || "",
            blocking: !!draft?.blocking,
            fromDraft: !!draft,
            sending: false,
            failed: false,
        });
        this.textarea = useElement("textarea");
        this.maxText = MAX_TEXT;
        this.canClick = this.pointing.canClick(); // an element was clicked: it can be given its click
        const zone = this.state.zone;
        const rect = zone?.el?.isConnected ? rectOf(zone) : { top: 80, left: 80, right: 80, bottom: 80 };
        this.position = panelPosition(rect);
        onMounted(() => {
            if (!pageHoldsCursor()) {
                this.textarea()?.focus();
            }
        });
    }

    get style() {
        const p = this.position;
        return p.sheet ? "" : `left: ${p.left}px; top: ${p.top}px; width: ${WIDTH}px;`;
    }

    readDraft() {
        try {
            const kept = browser.localStorage.getItem(this.key);
            return kept ? JSON.parse(kept) : null;
        } catch {
            return null;
        }
    }

    keepDraft() {
        try {
            if (this.local.text || this.local.blocking) {
                const draft = { text: this.local.text, blocking: this.local.blocking };
                browser.localStorage.setItem(this.key, JSON.stringify(draft));
            } else {
                browser.localStorage.removeItem(this.key);
            }
        } catch {
            // not kept: the panel still works
        }
    }

    dropDraft() {
        try {
            browser.localStorage.removeItem(this.key);
        } catch {
            // nothing kept
        }
    }

    onInput(ev) {
        this.local.text = ev.target.value.slice(0, MAX_TEXT);
        this.keepDraft();
    }

    onBlocking(ev) {
        this.local.blocking = ev.target.checked;
        this.keepDraft();
    }

    async send() {
        if (this.local.sending) {
            return;
        }
        this.local.sending = true;
        this.local.failed = false;
        try {
            await this.remarks.send({ text: this.local.text.trim(), blocking: this.local.blocking });
            this.dropDraft();
        } catch {
            this.local.failed = true; // what was typed stays: a remark is never lost in silence
            this.keepDraft();
        } finally {
            this.local.sending = false;
        }
    }

    /** The remark is left, what was typed kept as a draft of this place; the page gets the click. */
    clickThrough() {
        this.pointing.clickThrough();
    }

    cancel() {
        this.dropDraft();
        this.pointing.close();
    }
}
