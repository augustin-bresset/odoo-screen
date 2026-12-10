"""The canary of screen_point's odoo_dom.js: every name of Odoo it holds still names something.

Each export is tried on the screens below, as Odoo draws them now; where an
export gives two names for one thing ("a, b"), each is tried. At a version
jump of Odoo, the failure lists the names that match nothing any more, one
by one: those are the lines of odoo_dom.js to read again.
"""

from conftest import URL, admin, open_lot, open_screen

MODULE = "@screen_point/odoo_dom"

# The exports that take a name: the one each is tried with, on the probe's screens.
NAMES = {
    "fieldNamed": "weight",
    "headerNamed": "weight",
    "columnNamed": "weight",
    "buttonNamed": "action_confirm",
    "tabNamed": "notes",
    "menuNamed": "remark_probe.menu_probe_workshop",
}

# The names no screen of the tests can show, each with why. One that is found is to be taken out of here.
EXEMPT = {
    # of the module mail, which the tests do not install: read in its source
    ".o-mail-Chatter": "CHATTER",
    # FontAwesome's, still shipped: Odoo 20 draws its own icons (`.oi`), a suite or an older view may draw these
    ".fa": "ICON",
}


def alternatives(selector: str) -> list[str]:
    """The selectors of a list of selectors: cut at the commas that are not inside brackets or quotes."""
    found, current, depth, quote = [], "", 0, ""
    for char in selector:
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'":
            quote = char
        elif char in "([":
            depth += 1
        elif char in ")]":
            depth -= 1
        elif char == "," and not depth:
            found.append(current.strip())
            current = ""
            continue
        current += char
    return [*found, current.strip()]


def the_list(page):
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")


def the_menu_of_the_search(page):
    the_list(page)
    page.click(".o_searchview_dropdown_toggler")
    page.wait_for_selector(".o_group_by_menu")


def the_list_in_groups(page):
    the_menu_of_the_search(page)
    page.select_option(".o_add_custom_group_menu", "state")
    page.wait_for_selector(".o_group_header")


def the_board(page):
    open_screen(page, "action-remark_probe.action_probe?view_type=kanban", ".o_kanban_record")


def the_dialog(page):
    open_lot(page)
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts]")


def the_notification(page):
    """A lot without its name is not saved: Odoo says so in a notification."""
    open_screen(page, "action-remark_probe.action_probe/new", ".o_form_view .o_field_widget[name=name] input")
    page.fill(".o_field_widget[name=weight] input", "1")
    page.click(".o_form_button_save")
    page.wait_for_selector(".o_notification")


def the_apps(page):
    """Of the module base: the only screen of the tests with filters on its side."""
    open_screen(page, "action-base.open_module_tree", ".o_search_panel")


def a_group_of_users(page):
    """Of the module base: its buttons at the top count (`statinfo`), which the probe's do not."""
    group = admin("res.groups", "search", [], limit=1)[0]
    open_screen(page, f"action-base.action_res_groups/{group}", ".o_form_view .oe_stat_button")


def the_currency_of_the_company(page):
    """Of the module base: its form says in an alert that it is the company's."""
    currency = admin("res.company", "search_read", [], ["currency_id"], limit=1)[0]["currency_id"][0]
    open_screen(page, f"action-base.action_currency_form/{currency}", ".o_form_view .o_field_widget[name=name]")


# Every screen the names are tried on; `open_lot` is the form of a lot, with its tabs and the list of its pieces.
SCREENS = [
    open_lot,
    the_list,
    the_menu_of_the_search,
    the_list_in_groups,
    the_board,
    the_dialog,
    the_notification,
    the_apps,
    a_group_of_users,
    the_currency_of_the_company,
]


def test_alternatives_are_cut_at_the_commas_between_selectors():
    assert alternatives(".a, .b > c") == [".a", ".b > c"]
    assert alternatives('.a:not(.b, .c), [name="x,y"]') == [".a:not(.b, .c)", '[name="x,y"]']


def test_every_name_of_odoo_still_names_something(signed_in):
    page = signed_in("admin")  # the screens of base are the administrator's
    exports = page.evaluate(
        """([module, names]) => Object.entries(odoo.loader.modules.get(module)).map(([name, value]) => {
            if (typeof value !== "function") {
                return [name, value];
            }
            return [name, name in names ? value(names[name]) : null];
        })""",
        [MODULE, NAMES],
    )
    assert exports, f"{MODULE} exports nothing"
    unnamed = [name for name, selector in exports if selector is None]
    assert not unnamed, f"no name to try these with (NAMES): {unnamed}"
    strange = [name for name, selector in exports if not isinstance(selector, str)]
    assert not strange, f"not selectors: {strange}"

    wanted = {alt: name for name, selector in exports for alt in alternatives(selector)}
    found = set()
    for screen in SCREENS:
        screen(page)
        found.update(page.evaluate("(all) => all.filter((one) => document.querySelector(one))", list(wanted)))

    dead = [f"{wanted[alt]}: {alt}" for alt in wanted if alt not in found and alt not in EXEMPT]
    assert not dead, f"{len(dead)} name(s) of {MODULE} match nothing on {URL} any more:\n  " + "\n  ".join(dead)
    stale = [alt for alt in EXEMPT if alt in found or alt not in wanted]
    assert not stale, f"exempt for nothing, to take out of EXEMPT: {stale}"
