/**
 * In the systray: the button that turns remarking on, and "My remarks",
 * with the count of answers not read yet.
 */

import { Component, useState } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { _t } from "@web/core/l10n/translation";
import { deserializeDateTime, formatDateTime } from "@web/core/l10n/dates";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { sentenceOf } from "./remark_panel";

export const STATE_WORDS = {
    received: _t("Received"),
    seen: _t("Read"),
    done: _t("Answered"),
};

export class RemarkSystray extends Component {
    static template = "screen_remark.Systray";
    static components = { Dropdown };
    static props = {};

    setup() {
        this.remarks = useService("screen_remark");
        this.state = useState(this.remarks.state);
        this.local = useState({ mine: null });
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

    go(remark) {
        if (remark.url) {
            window.location.assign(remark.url);
        }
    }
}

registry.category("systray").add("screen_remark", { Component: RemarkSystray }, { sequence: 30 });
