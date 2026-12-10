/** A screen drawn by its own template, as a suite draws its screens: some controls bare, some zones named. */
import { Component, proxy } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";

/** A window opened by Odoo's dialog service, from a screen a suite draws. */
export class ProbeDialog extends Component {
    static template = "remark_probe.Dialog";
    static components = { Dialog };
}

export class Workshop extends Component {
    static template = "remark_probe.Workshop";
    setup() {
        this.state = proxy({ weighed: 0, prices: false, models: false, lot: null, tab: "pieces", loading: false });
        // what "Remark" gives back, read as the screen is set up; the lot takes a moment to come
        const restore = JSON.parse(sessionStorage.getItem("screen_remark:restore") || "null")?.["probe.workshop"];
        if (restore) {
            this.state.tab = restore.tab;
            this.state.prices = !!restore.prices;
            this.load(restore.lot);
        }
    }
    load(lot) {
        // a lot deleted since: only 1 and 2 exist
        this.state.loading = true;
        setTimeout(() => {
            this.state.lot = [1, 2].includes(lot) ? lot : null;
            this.state.loading = false;
        }, 800);
    }
    get remarkWhere() {
        return this.state.lot && !this.state.loading ? `Lot L${this.state.lot} \u203a ${this.state.tab}` : false;
    }
    get remarkState() {
        const { lot, tab, prices, loading } = this.state;
        const shown = { lot, tab, ...(prices && { prices }) }; // its window, when it is open
        return lot && !loading ? JSON.stringify({ "probe.workshop": shown }) : false;
    }
    openDialog() {
        this.env.services.dialog.add(ProbeDialog, {});
    }
    weigh() {
        this.state.weighed++;
    }
}
registry.category("actions").add("remark_probe.workshop", Workshop);
