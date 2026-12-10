/**
 * The module's own words for what is pointed at: the kind of a thing
 * (field, button, tab), and the parts of a screen of Odoo that carry no
 * label a person could read (zone.js names them `web.<part>`).
 */

import { _t } from "@web/core/l10n/translation";

export const ELEMENT_WORDS = {
    field: _t("field"),
    button: _t("button"),
    column: _t("column"),
    tab: _t("tab"),
    menu: _t("menu"),
    zone: _t("zone"),
    screen: _t("screen"),
    area: _t("area"),
};

export const PART_WORDS = {
    "web.search": _t("The search"),
    "web.search_panel": _t("The filters on the side"),
    "web.pager": _t("The page numbers"),
    "web.breadcrumb": _t("The path at the top"),
    "web.row": _t("A line of the list"),
    "web.group": _t("A group of the list"),
    "web.totals": _t("The totals"),
    "web.card": _t("A card"),
    "web.kanban_column": _t("A column of the board"),
    "web.navbar": _t("The top bar"),
    "web.user_menu": _t("The user menu"),
    "web.company": _t("The company"),
    "web.chatter": _t("The messages and the history"),
};

function word(name, label) {
    return label || (PART_WORDS[name] ? String(PART_WORDS[name]) : null);
}

/** A zone as zone.js found it, with the module's words where the page gives none. */
export function worded(zone) {
    if (!zone) {
        return zone;
    }
    return {
        ...zone,
        label: word(zone.name, zone.label),
        within: (zone.within || []).map((around) => ({ ...around, label: word(around.name, around.label) })),
        ...(zone.covers && { covers: zone.covers.map((thing) => ({ ...thing, label: word(thing.name, thing.label) })) }),
    };
}
