/**
 * The panel beside what was pointed at: what it is, in words; the person's
 * own words, if they have some; whether it stops them; Send. Nothing to
 * choose from: the author does not sort their remark, whoever reads it does.
 */

import { Component, onMounted, useRef, useState } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";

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

/** The sentence that says what was pointed at. */
export function sentenceOf(place, screenName) {
    const label = place.label || place.field || "";
    const on = place.dialog || screenName || "";
    if (!label && (place.element === "field" || place.element === "button")) {
        // a control drawn with no label anywhere: said by what it is, and where
        if (place.element === "button") {
            return on ? _t("A button, on %(on)s", { on }) : _t("A button");
        }
        return on ? _t("A field, on %(on)s", { on }) : _t("A field");
    }
    switch (place.element) {
        case "field":
            return on ? _t("The field %(label)s, on %(on)s", { label, on }) : _t("The field %(label)s", { label });
        case "button":
            return on ? _t("The button %(label)s, on %(on)s", { label, on }) : _t("The button %(label)s", { label });
        case "column":
            return on ? _t("The column %(label)s, on %(on)s", { label, on }) : _t("The column %(label)s", { label });
        case "menu":
            return _t("The menu %(label)s", { label });
        case "zone":
            return on ? _t("%(label)s, on %(on)s", { label, on }) : label;
        default:
            return _t("This screen: %(on)s", { on: on || label });
    }
}

function draftKey(place) {
    return `screen_remark:draft:${place.screen || ""}|${place.record_type || ""}|${place.field || place.label || ""}`;
}

export class RemarkPanel extends Component {
    static template = "screen_remark.Panel";
    static props = {};

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useState(this.remarks.state);
        const { place, screenName } = this.state.panel;
        this.place = place;
        this.sentence = sentenceOf(place, screenName);
        this.key = draftKey(place);
        const draft = this.readDraft();
        this.local = useState({
            text: draft?.text || "",
            blocking: !!draft?.blocking,
            fromDraft: !!draft,
            sending: false,
            failed: false,
        });
        this.textarea = useRef("text");
        this.maxText = MAX_TEXT;
        const rect = this.state.zone?.el?.getBoundingClientRect?.() || { top: 80, left: 80, right: 80, bottom: 80 };
        this.position = panelPosition(rect);
        onMounted(() => this.textarea.el?.focus());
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

    cancel() {
        this.dropDraft();
        this.remarks.close();
    }
}
