/**
 * Which pages of the documentation of Odoo go with a thing of a screen.
 *
 * Plain values in, plain values out: nothing of Odoo, nothing of the page.
 * The server says where the documentation starts for the person, the pages
 * the settings of the module point to and the page of its application; the
 * index (static/docs/<language>.json, written by tools/docs_index.py) holds
 * the title of every page and of every heading. A label of the screen is
 * matched against those titles.
 *
 * A match is a guess, and is said as one ("related"). It is kept only when
 * it is strong: no link is better than a wrong one.
 */

// Words that say nothing of what a title is about, in the languages the index is shipped in.
const HOLLOW = new Set(
    (
        "a an the of to in on for and or your my with by is are how " +
        "le la les l un une des du de d et ou en au aux pour sur par vos votre mes dans avec comment"
    ).split(" ")
);
const PART = 0.6; // the share of the words of the longer of two titles that the shorter must hold
const MAX_LINKS = 3;

/** The words of a title that tell it from another: without case, accents, a plural `s`, or hollow words. */
export function wordsOf(text) {
    const plain = String(text || "")
        .normalize("NFD")
        .replace(/[̀-ͯ]/g, "")
        .toLowerCase()
        .replace(/[^\p{L}\p{N}]+/gu, " ");
    const words = new Set();
    for (const word of plain.split(" ")) {
        if (word && !HOLLOW.has(word)) {
            words.add(word.length > 3 && word.endsWith("s") ? word.slice(0, -1) : word);
        }
    }
    return [...words];
}

/** How near two titles are, by their words: 1 when they are the same, the share held when one holds the other, else 0. */
export function nearness(a, b) {
    if (!a.length || !b.length) {
        return 0;
    }
    const [few, many] = a.length <= b.length ? [a, b] : [b, a];
    return few.every((word) => many.includes(word)) ? few.length / many.length : 0;
}

/** Whether a rank comes before another: by its first member that differs. */
function better(rank, other) {
    const at = rank.findIndex((value, i) => value !== other[i]);
    return at >= 0 && rank[at] > other[at];
}

/**
 * The index of a language, as a list: `{path, title, said, heading}`, `path` from the root of the
 * documentation. `said` is every way the entry is called, each as words: its title, its title without
 * what is between brackets ("Fiscal positions (tax and account mapping)"), and for a page the name of its
 * file (`payment_terms`), which says in two words what a title says in six.
 */
export function entriesOf(index) {
    const entries = [];
    const ways = (title, file) => {
        const said = [wordsOf(title)];
        const short = title.replace(/\s*\(.*\)\s*/g, " ");
        if (short.trim() && short !== title) {
            said.push(wordsOf(short));
        }
        if (file) {
            said.push(wordsOf(file));
        }
        return said.filter((words) => words.length);
    };
    for (const [page, [title, headings]] of Object.entries(index?.pages || {})) {
        const path = `/${page}.html`;
        entries.push({ path, title, said: ways(title, page.split("/").pop()), heading: false });
        for (const [anchor, heading] of headings || []) {
            entries.push({ path: `${path}#${anchor}`, title: heading, said: ways(heading), heading: true });
        }
    }
    return entries;
}

function under(path, root) {
    return !!root && (path.startsWith(`${root}/`) || path.startsWith(`${root}.html`));
}

/** Whether a title begins with all the words of a label: "Payment terms and installment plans". */
function begins(title, label) {
    return title.length > label.length && label.every((word) => title.slice(0, label.length).includes(word));
}

/**
 * How well an entry goes with the words of a label, or 0 when not well enough to be shown:
 *
 * - called the same: under the page of the module (`inside`), or anywhere for a page and a label of two
 *   words at least. A label of one word ("Name", "Date") found anywhere would be noise, and so would a
 *   heading of some other application;
 * - a page under that of the module whose title begins with the label;
 * - most of the same words, under the page of the module, two words at least on each side.
 *
 * A page counts for more than a heading.
 */
function strength(entry, words, inside) {
    let best = 0;
    for (const said of entry.said) {
        const near = nearness(words, said);
        if (near === 1) {
            best = Math.max(best, inside || (words.length >= 2 && !entry.heading) ? 1 : 0);
        } else if (inside && words.length >= 2) {
            if (!entry.heading && begins(said, words)) {
                best = Math.max(best, 0.9);
            } else if (near >= PART && said.length >= 2) {
                best = Math.max(best, near);
            }
        }
    }
    return best && best + (entry.heading ? 0 : 0.15);
}

/** The page or the heading that goes best with `label`, or null when none goes well (see `strength`). */
export function relatedTo(entries, label, root) {
    const words = wordsOf(label);
    let best = null;
    for (const entry of entries) {
        const inside = under(entry.path, root);
        const strong = strength(entry, words, inside);
        // under the module first; then the strongest; then the shortest address
        const rank = [inside ? 1 : 0, strong, -entry.path.length];
        if (strong && (!best || better(rank, best.rank))) {
            best = { entry, rank };
        }
    }
    return best ? best.entry : null;
}

/** The setting of the module that is called as the thing is: `{path, label}`, or null. */
export function settingFor(settings, label) {
    const words = wordsOf(label);
    return (settings || []).find((setting) => nearness(words, wordsOf(setting.label)) === 1) || null;
}

/** The title of the page at `path`, when the index has it. */
export function titleOf(entries, path) {
    return entries.find((entry) => entry.path === path)?.title || null;
}

/**
 * The links to show for a thing, best first, three at most; the search is
 * always the last. `docs` is what the server said (`{base, search, exact,
 * settings, root}`), `entries` the index (empty when it is not loaded),
 * `labels` what the thing and its screen are called, the thing first.
 *
 * Each is `{kind, url, title}`: `exact` (a page a setting points to),
 * `related` (a guess from the index), `root` (where the documentation of the
 * module starts), `search`.
 */
export function linksFor(docs, entries, labels) {
    if (!docs?.base) {
        return [];
    }
    const links = [];
    const add = (kind, path, title) => {
        const page = path.split("#")[0];
        if (!links.some((link) => link.path === path || (kind !== "exact" && link.path.split("#")[0] === page))) {
            links.push({ kind, path, url: docs.base + path, title: title || null });
        }
    };
    for (const page of docs.exact || []) {
        add("exact", page.path, page.label || titleOf(entries, page.path));
    }
    const named = labels.filter(Boolean);
    const setting = named.length ? settingFor(docs.settings, named[0]) : null;
    if (setting) {
        add("exact", setting.path, setting.label);
    }
    for (const label of named) {
        const found = relatedTo(entries, label, docs.root);
        if (found) {
            // the page of the module itself is no guess: it is said below, as what it is
            if (found.path !== `${docs.root}.html`) {
                add("related", found.path, found.title);
            }
            break;
        }
    }
    if (docs.root) {
        const path = `${docs.root}.html`;
        // with an index, a page it does not hold is a page that is not there
        if (!entries.length || titleOf(entries, path)) {
            add("root", path, titleOf(entries, path));
        }
    }
    const kept = links.slice(0, docs.search ? MAX_LINKS - 1 : MAX_LINKS).map(({ kind, url, title }) => ({ kind, url, title }));
    if (docs.search) {
        kept.push({ kind: "search", url: docs.search, title: null });
    }
    return kept;
}
