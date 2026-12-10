/**
 * "What is this?": a mode of pointing (see screen_point). The person points
 * at a thing, the server says what Odoo knows of it, and the panel shows it
 * with the pages of the documentation that go with it.
 *
 * What was answered is kept for as long as the page: a thing asked about
 * twice is asked of the server once. The index of the documentation is
 * loaded the first time an answer needs it, and never before.
 */

import { VIEW } from "@screen_point/odoo_dom";
import { _t } from "@web/core/l10n/translation";
import { InfoPanel } from "./info_panel";
import { entriesOf } from "./match";
import { browser, defineService, user, viewAt } from "./odoo";

export const MODE = "screen_info"; // the name of the mode
// The languages the index of the documentation is shipped in (static/docs/<language>.json).
const INDEXED = ["en", "fr"];
// What the server is told of a place: where the thing is by names, never where the click was.
const ASKED = ["screen", "view", "record_type", "menu", "element", "field", "label", "dialog"];

defineService(MODE, ["screen_point", "orm"], (env, { screen_point: pointing, orm }) => {
    const answers = new Map(); // what the server said, by language and by place
    const indexes = new Map(); // the index of each language asked for, as entries; empty when there is none

    pointing.add({
        name: MODE,
        hint: _t("Point at what you wonder about, then click it."),
        here: _t("What is this?"),
        word: _t("Info"),
        icon: "help",
        toggle: ".o_screen_info_toggle",
        Panel: InfoPanel,
        areas: false, // a question is about one thing
    });

    /** What is asked of the server for the thing chosen: its place, with the view it is drawn in. */
    function askedOf(place, zone) {
        const asked = {};
        for (const member of ASKED) {
            if (place[member]) {
                asked[member] = place[member];
            }
        }
        // a window pointed at as a whole is what holds its view: the view is looked for inside it
        const el = place.dialog && place.element === "screen" ? zone?.el?.querySelector(VIEW) || zone?.el : zone?.el;
        const view = el?.isConnected ? viewAt(el, VIEW) : null;
        if (view) {
            Object.assign(asked, { record_type: view.model }, view.view && { view: view.view });
        } else if (place.dialog) {
            delete asked.record_type; // the model of the screen under a window is not the window's
        }
        return asked;
    }

    const info = {
        /** Whether this mode is the one that is on. */
        get on() {
            return pointing.state.mode === MODE;
        },
        toggle() {
            pointing.toggle(MODE);
        },
        /** What the server says of the thing chosen (`pointing.state.panel`); an error when it cannot be asked. */
        about(panel, zone) {
            const asked = askedOf(panel.place, zone);
            const key = [user.lang, panel.key, asked.record_type || "", asked.view || ""].join("|");
            if (!answers.has(key)) {
                const answer = orm.silent.call("screen.info", "about", [asked]);
                answers.set(key, answer);
                answer.catch(() => answers.delete(key)); // asked again the next time
            }
            return answers.get(key);
        },
        /** The index of the documentation in a language, as entries (see match.js); empty when it is not shipped. */
        index(language) {
            if (!indexes.has(language)) {
                const loaded = INDEXED.includes(language)
                    ? browser
                          .fetch(`/screen_info/static/docs/${language}.json`)
                          .then((answer) => (answer.ok ? answer.json() : null))
                          .then(entriesOf)
                          .catch(() => [])
                    : Promise.resolve([]);
                indexes.set(language, loaded);
            }
            return indexes.get(language);
        },
    };
    return info;
});
