/**
 * The panel beside what was pointed at: what it is, in the words of the
 * page; its help; what it holds; the module it comes from; the window it is
 * on; where the documentation speaks of it. Each part only when there is
 * something to say. Nothing to fill in: it is read, then closed.
 */

import { ELEMENT_WORDS } from "@screen_point/words";
import { rectOf } from "@screen_point/zone";
import { linksFor } from "./match";
import { browser, Component, useElement, useOwnState, useService, useSharedState } from "./odoo";
import { factsOf, linkWords, TECHNICAL_WORDS } from "./words";

const WIDTH = 380;
const HEIGHT = 420; // the room kept under the top of the panel, when the screen has it
const GAP = 12; // between the panel and the thing, and the edges of the screen

/** Where the panel goes: right of the thing, else left, else below; a sheet at the bottom on a narrow screen. */
export function panelPosition(rect, width = window.innerWidth, height = window.innerHeight) {
    if (width < 600) {
        return { sheet: true };
    }
    const gap = GAP;
    const top = Math.max(gap, Math.min(rect.top, height - HEIGHT));
    if (rect.right + gap + WIDTH < width) {
        return { left: rect.right + gap, top };
    }
    if (rect.left - gap - WIDTH > 0) {
        return { left: rect.left - gap - WIDTH, top };
    }
    const left = Math.max(gap, Math.min(rect.left, width - WIDTH - gap));
    return { left, top: Math.max(gap, Math.min(rect.bottom + gap, height - HEIGHT)) };
}

export class InfoPanel extends Component {
    static template = "screen_info.Panel";

    setup() {
        this.info = useService("screen_info");
        this.pointing = useService("screen_point");
        this.state = useSharedState(this.pointing.state);
        const { place, screenName } = this.state.panel;
        const zone = this.state.zone;
        // as the page calls it; a window by its name; a thing the page gives no label, as Odoo calls it (see load)
        const label = place.label || (place.element === "screen" ? screenName : "") || "";
        this.kind = ELEMENT_WORDS[place.element] || "";
        this.around = place.within_label || "";
        this.canClick = this.pointing.canClick();
        const rect = zone?.el?.isConnected ? rectOf(zone) : { top: 80, left: 80, right: 80, bottom: 80 };
        this.position = panelPosition(rect);
        this.box = useElement("box");
        // loading, then what was answered (`said`) or that it could not be asked (`failed`)
        this.local = useOwnState({ label, top: this.position.top, loading: true, failed: false, said: null });
        this.load(this.state.panel, zone, [label, place.element === "screen" ? null : screenName]);
    }

    get style() {
        const p = this.position;
        const top = this.local.top;
        return p.sheet ? "" : `left: ${p.left}px; top: ${top}px; width: ${WIDTH}px; max-height: calc(100vh - ${top + GAP}px);`;
    }

    /** Once it is filled: the panel is moved up as far as it must to be read whole, when the screen has the room. */
    fit() {
        const box = this.box();
        if (box && !this.position.sheet && box.scrollHeight > box.clientHeight) {
            this.local.top = Math.max(GAP, window.innerHeight - box.scrollHeight - GAP - 4);
        }
    }

    async load(panel, zone, labels) {
        try {
            const answer = await this.info.about(panel, zone);
            const docs = answer.docs;
            const entries = docs ? await this.info.index(docs.language) : [];
            const thing = answer.thing || {};
            const names = answer.technical || null;
            this.local.label = this.local.label || thing.label || "";
            this.local.said = {
                help: [thing.help, thing.title].filter(Boolean),
                facts: factsOf(answer.thing),
                // the module that made the thing, then those that changed it
                module: answer.modules?.[0] || null,
                others: (answer.modules || [])
                    .slice(1, 6)
                    .map((module) => module.title)
                    .join(", "),
                screen: answer.screen || null,
                links: linksFor(docs, entries, [thing.label || labels[0], answer.screen?.name || labels[1]]).map(
                    (link) => ({ ...link, words: linkWords(link) })
                ),
                technical:
                    names &&
                    TECHNICAL_WORDS.filter(([name]) => names[name]?.length).map(([name, word]) => ({
                        name,
                        word,
                        value: [].concat(names[name]).join(", "),
                    })),
            };
        } catch {
            this.local.failed = true;
        } finally {
            this.local.loading = false;
            browser.setTimeout(() => this.fit(), 0); // once drawn
        }
    }

    /** Whether nothing more than its name is known of the thing. */
    get bare() {
        const said = this.local.said;
        return !!said && !said.help.length && !said.facts.length && !said.module && !said.screen;
    }

    /** The panel is left; the page gets the click, as without the mode, which stays on. */
    clickThrough() {
        this.pointing.clickThrough();
    }

    close() {
        this.pointing.close();
    }
}
