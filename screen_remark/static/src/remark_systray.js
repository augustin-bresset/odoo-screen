/**
 * In the systray: the button that turns remarking on, and "My remarks",
 * with the count of answers not read yet; for those who answer, the count
 * of remarks not seen yet on the button itself.
 */

import { _t } from "@web/core/l10n/translation";
import {
    Component,
    deserializeDateTime,
    Dropdown,
    formatDateTime,
    registry,
    useOwnState,
    useService,
    useSharedState,
} from "./odoo";
import { sentenceOf } from "./remark_panel";

export const STATE_WORDS = {
    received: _t("Received"),
    seen: _t("Read"),
    done: _t("Answered"),
};

export class RemarkSystray extends Component {
    static template = "screen_remark.Systray";
    static components = { Dropdown };

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useSharedState(this.remarks.state);
        this.local = useOwnState({ mine: null });
        this.words = STATE_WORDS;
    }

    toggle() {
        this.remarks.toggle();
    }

    async onOpened() {
        const mine = await this.remarks.mine();
        this.local.mine = mine.map((r) => ({
            ...r,
            sentence: sentenceOf(r, r.model_name),
            when: r.time ? formatDateTime(deserializeDateTime(r.time)) : "",
            fresh: !!r.answer && !r.answer_read,
        }));
        const answered = mine.filter((r) => r.answer && !r.answer_read).map((r) => r.id);
        if (answered.length) {
            await this.remarks.read(answered);
            await this.remarks.count();
        }
    }

    /** The screen of the remark, and on it the thing it points at. */
    go(remark) {
        this.remarks.goTo({ ...remark.spot, url: remark.url });
    }
}

registry.category("systray").add("screen_remark", { Component: RemarkSystray }, { sequence: 30 });
