""" "What is this?" (screen_info): point at a thing, read what Odoo says of it."""

import json
import re
from pathlib import Path

import pytest
from conftest import admin, centre, groups, hover, lot_id, open_lot, open_screen, turn_on

DOCS = "https://www.odoo.com/documentation/20.0"
WEIGHT = ".o_field_widget[name=weight] input"
PANEL = ".o_screen_info_panel"
ABOUT = "/screen.info/about"  # the one call the panel makes
SOURCES = Path(__file__).resolve().parents[2] / "screen_info" / "static" / "src"
MATCH = "odoo.loader.modules.get('@screen_info/match')"


def info_on(page):
    page.click(".o_screen_info_toggle")
    page.wait_for_selector(".o_screen_info_band")


def ask(page, selector):
    """With the mode on: a click on `selector`; the panel, once the server has answered."""
    x, y = centre(page, selector)
    page.mouse.move(x, y)
    page.wait_for_timeout(100)
    page.mouse.click(x, y)
    page.wait_for_selector(
        f"{PANEL} .o_screen_info_docs, {PANEL} .o_screen_info_failed, {PANEL} .o_screen_info_nothing"
    )
    return page.inner_text(PANEL)


def links(page):
    return page.eval_on_selector_all(
        f"{PANEL} .o_screen_info_docs a",
        "(all) => all.map((a) => [a.dataset.kind, a.href, a.target, a.rel, a.innerText])",
    )


def text_of(page, selector):
    return page.inner_text(f"{PANEL} {selector}").strip()


# --- The panel --------------------------------------------------------------------


def test_a_field_says_what_it_is(signed_in):
    page = signed_in()
    open_lot(page)
    info_on(page)
    assert page.inner_text(".o_screen_info_band").startswith("Point at what you wonder about")
    hover(page, WEIGHT)
    assert page.inner_text(".o_screen_info_tag").startswith("Weight")
    ask(page, WEIGHT)
    assert text_of(page, ".o_screen_info_label") == "Weight"
    assert text_of(page, ".o_screen_info_kind") == "field"
    assert text_of(page, ".o_screen_info_around") == "In Measures"
    assert text_of(page, ".o_screen_info_help") == "What the lot weighs, in grams."
    assert text_of(page, ".o_screen_info_facts") == "A number."
    # where it comes from: the module, as it says itself
    module = text_of(page, ".o_screen_info_modules")
    assert "Remark probe" in module and "Screens made to be pointed at" in module and "by augustin-bresset" in module
    # the window it is on, and the menu that leads to it
    window = text_of(page, ".o_screen_info_screen")
    assert "Lots" in window and "Menu: Probe \u203a Lots" in window and "Its records: Lot" in window
    # the documentation: nothing to guess for the probe, the search is there
    assert links(page) == [
        ["search", f"{DOCS}/search.html?q=Weight", "_blank", "noopener noreferrer", "Search the documentation"]
    ]
    # the names Odoo knows it by are not for everyone, and no value is ever read
    assert page.locator(f"{PANEL} .o_screen_info_technical").count() == 0
    assert "12.5" not in page.inner_text(PANEL)


def test_a_button_and_a_column(signed_in):
    admin("remark.probe", "write", [lot_id()], {"state": "draft"})
    page = signed_in()
    open_lot(page)
    info_on(page)
    said = ask(page, "button[name=action_split]")
    assert text_of(page, ".o_screen_info_label") == "Split" and text_of(page, ".o_screen_info_kind") == "button"
    assert text_of(page, ".o_screen_info_help") == "Cuts the lot in equal parts."
    assert "Remark probe" in said
    assert links(page)[-1][1] == f"{DOCS}/search.html?q=Split"
    assert page.locator(".o_dialog").count() == 0  # pointed at, never pressed
    page.keyboard.press("Escape")
    # a button without a help: its name, where it comes from, and that nothing more is said
    ask(page, "button[name=action_confirm]")
    assert text_of(page, ".o_screen_info_label") == "Confirm"
    assert page.locator(f"{PANEL} .o_screen_info_help").count() == 0
    assert admin("remark.probe", "read", [lot_id()], ["state"])[0]["state"] == "draft"
    page.keyboard.press("Escape")
    # a column of the list of a form: the field of the lines
    ask(page, ".o_field_widget[name=line_ids] th[data-name=amount]")
    assert text_of(page, ".o_screen_info_label") == "Amount" and text_of(page, ".o_screen_info_kind") == "column"
    assert text_of(page, ".o_screen_info_facts") == "A number."
    assert text_of(page, ".o_screen_info_around") == "In Pieces"


def test_a_choice_a_tab_a_menu_and_the_window(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_view .o_data_row")
    info_on(page)
    ask(page, "th[data-name=state]")
    assert text_of(page, ".o_screen_info_facts").splitlines() == [
        "One choice in a list.",
        "The choices: Draft, Confirmed.",
    ]
    page.keyboard.press("Escape")
    # a part of the screen: the window it is on
    ask(page, ".o_list_renderer tfoot")
    assert "Lots" in text_of(page, ".o_screen_info_screen")
    page.keyboard.press("Escape")
    # a menu: where it is, and the window it opens
    ask(page, "[data-menu-xmlid='remark_probe.menu_probe_workshop']")
    assert text_of(page, ".o_screen_info_label") == "Workshop" and text_of(page, ".o_screen_info_kind") == "menu"
    assert text_of(page, ".o_screen_info_facts") == "Where it is: Probe \u203a Workshop."
    assert text_of(page, ".o_screen_info_screen").startswith("THE WINDOW IT OPENS")
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    # a tab of a form
    open_lot(page)
    info_on(page)
    ask(page, ".o_notebook_headers .nav-link >> text=Notes")
    assert text_of(page, ".o_screen_info_label") == "Notes" and text_of(page, ".o_screen_info_kind") == "tab"
    assert links(page)[-1][1] == f"{DOCS}/search.html?q=Notes"


def test_in_a_window_the_field_is_the_window_s(signed_in):
    """The form of a wizard shows another model than the screen under it: the view around the field says which."""
    page = signed_in("keeper")
    open_lot(page)
    info_on(page)
    ask(page, "button[name=action_split]")
    page.click(".o_screen_info_click")  # the button gets its click, the mode stays on
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts]")
    assert page.locator(".o_screen_info_band").count() == 1
    ask(page, ".o_dialog .o_field_widget[name=parts] input")
    assert text_of(page, ".o_screen_info_label") == "Parts"
    assert text_of(page, ".o_screen_info_facts") == "A whole number."
    names = page.eval_on_selector_all(
        f"{PANEL} dd", "(all) => Object.fromEntries(all.map((d) => [d.dataset.name, d.innerText]))"
    )
    assert names == {"model": "remark.probe.split", "field": "parts", "modules": "remark_probe"}
    assert page.locator(f"{PANEL} .o_screen_info_screen").count() == 0  # the window under it is not the dialog's
    page.keyboard.press("Escape")
    # the window itself: what it is about
    ask(page, ".o_dialog .modal-header")
    assert text_of(page, ".o_screen_info_label") == "Split the lot"
    assert text_of(page, ".o_screen_info_facts") == "A window about: Split the lot."


def test_the_technical_names_for_those_who_may_read_them(signed_in):
    page = signed_in("keeper")
    open_lot(page)
    info_on(page)
    ask(page, WEIGHT)
    names = page.eval_on_selector_all(
        f"{PANEL} dd", "(all) => Object.fromEntries(all.map((d) => [d.dataset.name, d.innerText]))"
    )
    assert names == {
        "model": "remark.probe",
        "field": "weight",
        "action": "remark_probe.action_probe",
        "modules": "remark_probe",
    }
    page.keyboard.press("Escape")
    ask(page, "button[name=action_split]")
    assert page.inner_text(f"{PANEL} dd[data-name=method]") == "action_split"


def test_a_screen_of_odoo_itself(signed_in):
    """The users of Odoo, as its keeper sees them: a field of `base`, with the page of its application."""
    page = signed_in("admin")
    open_screen(page, "action-base.action_res_users", ".o_list_view .o_data_row")
    info_on(page)
    ask(page, "th[data-name=login]")
    assert text_of(page, ".o_screen_info_label") == "Login"
    assert text_of(page, ".o_screen_info_help") == "Used to log into the system"
    assert "It must be filled in." in text_of(page, ".o_screen_info_facts")
    assert "Base" in text_of(page, ".o_screen_info_modules")
    assert "Users" in text_of(page, ".o_screen_info_screen")
    found = links(page)
    assert [link[0] for link in found] == ["related", "root", "search"]
    # the screen is called as a page of the documentation is: a guess, said as one
    assert found[0][1] == f"{DOCS}/applications/general/users.html" and found[0][4] == "Related, perhaps: Users"
    assert found[1][1] == f"{DOCS}/applications/general.html"
    assert found[2][1] == f"{DOCS}/search.html?q=Login"


# --- The mode ---------------------------------------------------------------------


def test_one_mode_at_a_time(signed_in):
    page = signed_in()
    open_lot(page)
    info_on(page)
    assert page.get_attribute(".o_screen_info_toggle", "aria-pressed") == "true"
    ask(page, WEIGHT)
    turn_on(page)  # the button of remarking
    assert page.locator(".o_screen_info_band").count() == 0 and page.locator(PANEL).count() == 0
    assert page.get_attribute(".o_screen_info_toggle", "aria-pressed") == "false"
    classes = (page.get_attribute("body", "class") or "").split()
    assert "o_screen_remark_on" in classes and "o_screen_info_on" not in classes
    # and back: remarking is turned off
    info_on(page)
    assert page.locator(".o_screen_remark_band").count() == 0
    # its own colour, not that of remarking
    colour = page.evaluate("getComputedStyle(document.querySelector('.o_screen_info_band')).backgroundColor")
    assert colour == "rgb(143, 95, 168)"
    # a press that moves draws no area: a question is about one thing
    box = page.locator(".o_form_sheet").bounding_box()
    page.mouse.move(box["x"] + 20, box["y"] + 20)
    page.mouse.down()
    page.mouse.move(box["x"] + 200, box["y"] + 120, steps=5)
    assert not page.is_visible(".o_screen_info_area")
    page.mouse.up()


def test_escape_closes_the_panel_then_the_mode(signed_in):
    page = signed_in()
    open_lot(page)
    info_on(page)
    ask(page, WEIGHT)
    page.keyboard.press("Escape")
    page.wait_for_selector(PANEL, state="detached", timeout=3000)
    assert page.locator(".o_screen_info_band").count() == 1
    ask(page, WEIGHT)
    page.click(".o_screen_info_close")
    page.wait_for_selector(PANEL, state="detached", timeout=3000)
    page.keyboard.press("Escape")
    page.wait_for_selector(".o_screen_info_band", state="detached", timeout=3000)
    assert "o_screen_info_on" not in (page.get_attribute("body", "class") or "")


def test_asked_once_and_the_index_only_when_used(signed_in):
    page = signed_in()
    asked, posted = [], []
    page.on("request", lambda request: asked.append(request.url))
    page.on("request", lambda request: ABOUT in request.url and posted.append(request.post_data))
    open_lot(page)
    page.wait_for_timeout(500)
    assert not [url for url in asked if "/screen_info/static/docs/" in url]  # nothing before the mode is used
    info_on(page)
    ask(page, WEIGHT)
    page.keyboard.press("Escape")
    ask(page, WEIGHT)
    page.keyboard.press("Escape")
    ask(page, "button[name=action_split]")
    assert len([url for url in asked if ABOUT in url]) == 2  # the field once, the button once
    assert len([url for url in asked if url.endswith("/screen_info/static/docs/en.json")]) == 1
    # and only the names of the place are sent: no value, no address, no record
    for sent in posted:
        place = json.loads(sent)["params"]["args"][0]
        assert set(place) <= {"screen", "view", "record_type", "menu", "element", "field", "label"}, place


def test_the_server_does_not_answer(signed_in):
    page = signed_in()
    open_lot(page)
    page.route(f"**{ABOUT}", lambda route: route.abort())
    info_on(page)
    said = ask(page, WEIGHT)
    assert "This could not be read from the server" in said
    assert "Weight" in said  # what the page knows is still said
    assert page.locator(".o_error_dialog, .o_notification").count() == 0  # said in the panel, and nowhere else
    # asked again the next time
    page.unroute(f"**{ABOUT}")
    page.keyboard.press("Escape")
    assert "A number." in ask(page, WEIGHT)


def test_by_touch_the_tag_asks(signed_in):
    page = signed_in(touch=True, width=500)
    open_lot(page)
    page.wait_for_selector(".o_screen_info_toggle, .o_screen_info_float")
    page.locator(".o_screen_info_toggle, .o_screen_info_float").first.tap()
    page.wait_for_selector(".o_screen_info_band")
    page.locator(WEIGHT).tap()
    page.wait_for_selector(".o_screen_info_here")
    assert page.inner_text(".o_screen_info_here") == "What is this?"
    page.locator(".o_screen_info_here").tap()
    page.wait_for_selector(f"{PANEL}.o_sheet .o_screen_info_docs")
    assert text_of(page, ".o_screen_info_label") == "Weight"


# --- In French --------------------------------------------------------------------


@pytest.fixture(scope="module")
def french():
    ids = admin("res.lang", "search", [("code", "=", "fr_FR"), ("active", "in", [True, False])])
    wizard = admin("base.language.install", "create", {"lang_ids": [(6, 0, ids)], "overwrite": True})
    admin("base.language.install", "lang_install", [wizard])
    if not admin("res.users", "search", [("login", "=", "francine")]):
        person = {"login": "francine", "name": "Francine Info", "password": "francine", "lang": "fr_FR"}
        admin("res.users", "create", {**person, **groups("base.group_user", "screen_info.group_info_technical")})


def test_in_french(signed_in, french):
    page = signed_in("francine")
    asked = []
    page.on("request", lambda request: asked.append(request.url))
    open_lot(page)
    assert "Qu'est-ce que c'est ?" in page.inner_text(".o_screen_info_systray")
    info_on(page)
    assert page.inner_text(".o_screen_info_band").startswith("Pointez ce qui vous intrigue")
    said = ask(page, WEIGHT)
    assert text_of(page, ".o_screen_info_kind") == "champ"
    assert text_of(page, ".o_screen_info_facts") == "Un nombre."
    assert "Provient de" in said or "PROVIENT DE" in said
    assert links(page) == [
        [
            "search",
            f"{DOCS}/fr/search.html?q=Weight",
            "_blank",
            "noopener noreferrer",
            "Chercher dans la documentation",
        ]
    ]
    assert next(url for url in asked if "/screen_info/static/docs/" in url).endswith("/fr.json")
    # nothing English of the module is left ("Weight", "Measures", "Lots", "Probe" are the probe's own words)
    left = [
        word
        for word in ("Comes from", "The window", "Menu:", "In Measures", "Technical", "Model", "Search")
        if word in said
    ]
    assert left == [], said


# --- Matching a label with the documentation: plain code ---------------------------

INDEX = {
    "pages": {
        "applications/sales/crm": ["CRM", [["crm-stages", "Stages"]]],
        "applications/sales/crm/pipeline": ["Organize the pipeline", [["pipeline-lost", "Lost reasons"]]],
        "applications/sales/crm/track_leads/lead_scoring": ["Assign leads with predictive lead scoring", []],
        "applications/finance/accounting/customer_invoices/payment_terms": [
            "Payment terms and installment plans",
            [["payment-terms-use", "Using payment terms"]],
        ],
        "applications/finance/accounting/customer_invoices/cash_discounts": [
            "Cash discounts",
            [["cash-discounts-payment-terms", "Payment terms"]],
        ],
        "applications/finance/accounting/taxes/fiscal_positions": ["Fiscal positions (tax and account mapping)", []],
        "applications/finance/fiscal_localizations/south_korea": ["South Korea", [["kr-fiscal", "Fiscal positions"]]],
        "applications/general/users": ["Utilisateurs et accès", [["users-name", "Nom"]]],
    }
}
ACCOUNTING = "/applications/finance/accounting"
CRM = "/applications/sales/crm"


@pytest.fixture
def match(signed_in):
    page = signed_in()

    def related(label, root=None, index=INDEX):
        return page.evaluate(
            f"""([index, label, root]) => {{
                const {{ entriesOf, relatedTo }} = {MATCH};
                const found = relatedTo(entriesOf(index), label, root);
                return found && found.path;
            }}""",
            [index, label, root],
        )

    def run(code, *args):
        return page.evaluate(f"(args) => {{ const match = {MATCH}; return ({code})(match, ...args); }}", list(args))

    related.run = run
    related.page = page
    return related


def test_words_are_compared_without_case_accents_or_plural(match):
    words = "(match, text) => match.wordsOf(text)"
    assert match.run(words, "Conditions de Paiement") == ["condition", "paiement"]
    assert match.run(words, "Règles d\u2019accès") == match.run(words, "regle acces") == ["regle", "acce"]
    assert match.run(words, "The Bill of Materials") == ["bill", "material"]
    assert match.run(words, "Tax ID") == ["tax", "id"]  # a short word keeps its last letter
    assert match.run(words, "  ") == [] and match.run(words, None) == []
    near = "(match, a, b) => match.nearness(match.wordsOf(a), match.wordsOf(b))"
    assert match.run(near, "Payment Terms", "payment term") == 1
    assert match.run(near, "Payment terms", "Using payment terms") == pytest.approx(2 / 3)
    assert match.run(near, "Payment terms", "Payment terminals") == 0
    assert match.run(near, "", "Payment") == 0


def test_a_label_is_matched_only_when_it_is_strong(match):
    # the page called as the label, by its title without what is in brackets, before a heading elsewhere
    assert match("Fiscal Position", ACCOUNTING) == f"{ACCOUNTING}/taxes/fiscal_positions.html"
    # a page whose title begins with the label, before a heading that is the label
    assert match("Payment Terms", ACCOUNTING) == f"{ACCOUNTING}/customer_invoices/payment_terms.html"
    # a page by the name of its file, where its title says it in a sentence
    assert match("Pipeline", CRM) == f"{CRM}/pipeline.html"
    assert match("Lead Scoring") == f"{CRM}/track_leads/lead_scoring.html"
    # a heading, under the page of the module only
    assert match("Stages", CRM) == f"{CRM}.html#crm-stages"
    assert match("Stages") is None and match("Stages", ACCOUNTING) is None
    assert match("Lost reasons", CRM) == f"{CRM}/pipeline.html#pipeline-lost"
    assert match("Lost reasons", ACCOUNTING) is None  # a heading of another application
    assert match("Fiscal Position", CRM) == f"{ACCOUNTING}/taxes/fiscal_positions.html"  # a page, called the same
    # one word found anywhere is noise; so is a part of the words outside the module
    assert match("Nom") is None and match("Pipeline") is None
    assert match("Payment Terms") == f"{ACCOUNTING}/customer_invoices/payment_terms.html"  # a page, by its file
    assert match("Cash discounts and payment") is None and match("Payment terms plans", CRM) is None
    assert match("Lost", CRM) is None and match("Name", CRM) is None and match("", CRM) is None


def test_the_links_best_first_three_at_most_the_search_last(match):
    links = "(match, docs, index, labels) => match.linksFor(docs, match.entriesOf(index), labels)"
    base = "https://www.odoo.com/documentation/20.0/fr"
    docs = {
        "base": base,
        "search": f"{base}/search.html?q=Pipeline",
        "root": CRM,
        "settings": [{"path": f"{CRM}/acquire_leads.html#leads", "label": "Leads"}],
    }
    found = match.run(links, docs, INDEX, ["Pipeline", "Opportunities"])
    assert found == [
        {"kind": "related", "url": f"{base}{CRM}/pipeline.html", "title": "Organize the pipeline"},
        {"kind": "root", "url": f"{base}{CRM}.html", "title": "CRM"},
        {"kind": "search", "url": f"{base}/search.html?q=Pipeline", "title": None},
    ]
    # the setting of the module called as the thing is: its page, exactly; then two more at most
    found = match.run(links, docs, INDEX, ["Leads", "Pipeline"])
    assert [link["kind"] for link in found] == ["exact", "related", "search"]
    assert found[0] == {"kind": "exact", "url": f"{base}{CRM}/acquire_leads.html#leads", "title": "Leads"}
    # the page of a setting pointed at itself comes first, and is not given twice
    exact = {**docs, "exact": [{"path": f"{CRM}/pipeline.html", "label": "Pipeline"}]}
    found = match.run(links, exact, INDEX, ["Pipeline", None])
    assert [(link["kind"], link["url"]) for link in found] == [
        ("exact", f"{base}{CRM}/pipeline.html"),
        ("root", f"{base}{CRM}.html"),
        ("search", f"{base}/search.html?q=Pipeline"),
    ]
    # the window called as the page of its module is: that page, said as what it is and not as a guess
    found = match.run(links, docs, INDEX, ["Probability", "CRM"])
    assert [(link["kind"], link["title"]) for link in found] == [("root", "CRM"), ("search", None)]
    # nothing known: the search alone; no index: the page of the module is still given, without a title
    assert [link["kind"] for link in match.run(links, {"base": base, "search": "s"}, INDEX, ["Nothing"])] == ["search"]
    bare = match.run(links, docs, {}, ["Pipeline"])
    assert [(link["kind"], link["title"]) for link in bare] == [("root", None), ("search", None)]
    # a page the index does not hold is not there; and no answer, no link
    assert [link["kind"] for link in match.run(links, {**docs, "root": "/applications/gone"}, INDEX, ["x"])] == [
        "search"
    ]
    assert match.run(links, {}, INDEX, ["Pipeline"]) == []


@pytest.mark.parametrize(
    ("language", "label", "root", "page"),
    [
        ("en", "Payment Terms", ACCOUNTING, f"{ACCOUNTING}/customer_invoices/payment_terms.html"),
        ("en", "Fiscal Position", ACCOUNTING, f"{ACCOUNTING}/taxes/fiscal_positions.html"),
        (
            "en",
            "Pricelist",
            "/applications/sales/sales",
            "/applications/sales/sales/products_prices/prices/pricing.html",
        ),
        ("en", "Access Rights", "/applications/general", "/applications/general/users/access_rights.html"),
        ("en", "Name", CRM, None),
        ("en", "Customer", "/applications/sales/sales", None),
        ("en", "Weight", None, None),
        ("fr", "Conditions de paiement", ACCOUNTING, f"{ACCOUNTING}/customer_invoices/payment_terms.html"),
        ("fr", "Droits d'accès", "/applications/general", "/applications/general/users/access_rights.html"),
        ("fr", "Nom", CRM, None),
    ],
)
def test_on_the_index_that_is_shipped(match, language, label, root, page):
    found = match.page.evaluate(
        f"""async ([language, label, root]) => {{
            const {{ entriesOf, relatedTo }} = {MATCH};
            const index = await (await fetch(`/screen_info/static/docs/${{language}}.json`)).json();
            const found = relatedTo(entriesOf(index), label, root);
            return [index.lang, index.version, found && found.path];
        }}""",
        [language, label, root],
    )
    assert found == [language, "20.0", page]


# --- By itself --------------------------------------------------------------------


def test_it_knows_no_other_mode():
    """screen_info is installed without screen_remark: nothing of it is imported, nothing of its classes is used."""
    for source in sorted(SOURCES.iterdir()):
        text = source.read_text(encoding="utf-8")
        assert "screen_remark" not in text, source.name
        if source.suffix == ".js" and source.name != "odoo.js":
            # what is Odoo's comes through the seam; `_t` is the one exception, as in the other modules
            imported = re.findall(r'from "(@[^"]+)"', text)
            allowed = [
                name for name in imported if name.startswith("@screen_point/") or name == "@web/core/l10n/translation"
            ]
            assert imported == allowed, source.name
