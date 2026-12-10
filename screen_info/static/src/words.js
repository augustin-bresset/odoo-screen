/**
 * The module's own words for what Odoo says of a field in names of its own:
 * what kind of value it holds, whether it must be filled, where its value
 * comes from. Plain words, for someone who never read a model.
 */

import { _t } from "@web/core/l10n/translation";

// What a field holds, by the type Odoo gives it. A type that is not here is not said.
const TYPE_WORDS = {
    char: _t("A short text."),
    text: _t("A text of several lines."),
    html: _t("A text with its layout."),
    integer: _t("A whole number."),
    float: _t("A number."),
    monetary: _t("An amount of money."),
    boolean: _t("Yes or no."),
    date: _t("A date."),
    datetime: _t("A date and a time."),
    selection: _t("One choice in a list."),
    binary: _t("A file."),
    image: _t("An image."),
    reference: _t("A link to a record."),
    properties: _t("Fields the people of the company add themselves."),
};

function typeOf(thing) {
    const model = thing.relation;
    switch (thing.type) {
        case "many2one":
            return model
                ? _t("One record of %(model)s, chosen among those that exist.", { model })
                : _t("One record, chosen among those that exist.");
        case "one2many":
            return model ? _t("A list of %(model)s, made here.", { model }) : _t("A list of records, made here.");
        case "many2many":
            return model
                ? _t("Several records of %(model)s, chosen among those that exist.", { model })
                : _t("Several records, chosen among those that exist.");
        default:
            return TYPE_WORDS[thing.type] ? String(TYPE_WORDS[thing.type]) : null;
    }
}

/** What the server said of a thing (`thing` of the answer), as sentences a person reads: one per fact. */
export function factsOf(thing) {
    const facts = [];
    if (!thing) {
        return facts;
    }
    if (thing.kind === "field") {
        facts.push(typeOf(thing));
        if (thing.choices?.length) {
            const choices = thing.choices.join(", ");
            facts.push(
                thing.more_choices
                    ? _t("The choices: %(choices)s, and %(count)s more.", { choices, count: thing.more_choices })
                    : _t("The choices: %(choices)s.", { choices })
            );
        }
        if (thing.required === "always") {
            facts.push(_t("It must be filled in."));
        } else if (thing.required) {
            facts.push(_t("It must be filled in, in some cases."));
        }
        if (Array.isArray(thing.copied)) {
            facts.push(_t("It is copied from: %(path)s.", { path: thing.copied.join(" › ") }));
        } else if (thing.copied) {
            facts.push(_t("It is copied from another field."));
        } else if (thing.computed) {
            facts.push(_t("Odoo works it out by itself."));
        }
        if (thing.readonly === "always") {
            facts.push(_t("It cannot be changed here."));
        } else if (thing.readonly) {
            facts.push(_t("It cannot be changed in some cases."));
        }
    }
    if (thing.kind === "button" && thing.opens) {
        facts.push(_t("It opens: %(window)s.", { window: thing.opens }));
    }
    if (thing.kind === "menu" && thing.path?.length > 1) {
        facts.push(_t("Where it is: %(path)s.", { path: thing.path.join(" › ") }));
    }
    if (thing.kind === "screen" && thing.model) {
        facts.push(_t("A window about: %(model)s.", { model: thing.model }));
    }
    return facts.filter(Boolean);
}

/** The words of a link to the documentation, by its kind (see linksFor, match.js). */
export function linkWords(link) {
    const title = link.title;
    switch (link.kind) {
        case "exact":
            return title ? _t("The page of the setting: %(title)s", { title }) : _t("The page of this setting");
        case "related":
            return _t("Related, perhaps: %(title)s", { title });
        case "root":
            return title ? _t("The documentation of %(title)s", { title }) : _t("The documentation of this application");
        default:
            return _t("Search the documentation");
    }
}

// The names Odoo knows a thing by, in the order they are shown to those who may read them.
export const TECHNICAL_WORDS = [
    ["model", _t("Model")],
    ["field", _t("Field")],
    ["path", _t("Path")],
    ["related", _t("Copied from")],
    ["method", _t("Method")],
    ["action", _t("Action")],
    ["menu", _t("Menu")],
    ["modules", _t("Modules")],
];
