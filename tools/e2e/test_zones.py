"""Finding what is pointed at (zone.js), on the probe's screens: one test per kind of thing."""

from conftest import ADD_A_LINE, admin, hover, labels_of, open_lot, open_screen, outline_of, turn_on, zone_at

WEIGHT = {"element": "field", "name": "weight", "label": "Weight"}


def test_a_field_of_a_form_and_its_label(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, ".o_field_widget[name=weight] input") == WEIGHT


def test_the_label_of_a_field_is_the_field(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, "label.o_form_label:text-is('Weight')") == WEIGHT
    # shown read-only, the field has no element the label points at: the field of the same row
    assert zone_at(page, "label.o_form_label:text-is('Origin')") == {
        "element": "field",
        "name": "origin",
        "label": "Origin",
    }
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts]")
    assert zone_at(page, ".o_dialog label.o_form_label") == {"element": "field", "name": "parts", "label": "Parts"}


def test_the_outline_wraps_a_field_and_its_label(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    boxes = []
    for selector in ("label.o_form_label:text-is('Weight')", ".o_field_widget[name=weight] input"):
        hover(page, selector)
        boxes.append(outline_of(page))
    label = page.locator("label.o_form_label:text-is('Weight')").bounding_box()
    field = page.locator(".o_field_widget[name=weight]").bounding_box()
    for box in boxes:  # pointed at by its label or by itself: the same box, around both
        assert abs(box["left"] - label["x"]) < 1.5
        assert abs(box["right"] - (field["x"] + field["width"])) < 1.5
        assert abs(box["top"] - min(label["y"], field["y"])) < 1.5


def test_a_tab_and_what_is_under_it(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, ".o_notebook_headers .nav-link[name=notes]") == {
        "element": "tab",
        "name": "notes",
        "label": "Notes",
    }
    column = zone_at(page, ".o_field_widget[name=line_ids] th[data-name=amount]", within=True)
    assert column["within"] == [["tab", "pieces", "Pieces"], ["field", "line_ids", None]]


def test_the_title_of_a_group(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, ".o_horizontal_separator") == {"element": "zone", "name": "web.section", "label": "Measures"}
    field = zone_at(page, ".o_field_widget[name=weight] input", within=True)
    assert field["within"] == [["zone", "web.section", "Measures"]]


def test_what_a_list_inside_a_form_offers(signed_in):
    page = signed_in()
    open_lot(page)
    around = [["tab", "pieces", "Pieces"], ["field", "line_ids", None]]
    add = zone_at(page, ADD_A_LINE, within=True)
    assert add == {"element": "button", "name": None, "label": "Add a line", "within": around}
    remove = zone_at(page, ".o_field_widget[name=line_ids] .o_list_record_remove button", within=True)
    assert remove == {"element": "button", "name": "delete", "label": "Delete row", "within": around}
    # beside the button, the line; under the lines, the totals: never the whole list
    line = zone_at(page, ".o_field_widget[name=line_ids] .o_list_record_remove", within=True)
    assert line == {"element": "zone", "name": "web.row", "label": None, "within": around}
    assert zone_at(page, ".o_field_widget[name=line_ids] tfoot")["name"] == "web.totals"


def test_a_field_without_a_label_on_the_page(signed_in):
    page = signed_in()
    open_lot(page)
    found = zone_at(page, ".oe_title .o_field_widget[name=name]")
    assert (found["element"], found["name"]) == ("field", "name")  # the server names it (Lot)


def test_the_status_bar_is_a_field(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, ".o_statusbar_status")["name"] == "state"


def test_buttons_of_the_header_and_the_box(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, "button[name=action_confirm]") == {
        "element": "button",
        "name": "action_confirm",
        "label": "Confirm",
    }
    stat = zone_at(page, "button[name=action_open_lines]")
    assert stat == {"element": "button", "name": "action_open_lines", "label": "Pieces"}


def test_a_column_of_a_list_inside_a_form(signed_in):
    page = signed_in()
    open_lot(page)
    assert zone_at(page, ".o_field_widget[name=line_ids] th[data-name=amount]") == {
        "element": "column",
        "name": "line_ids.amount",
        "label": "Amount",
    }
    cell = zone_at(page, ".o_field_widget[name=line_ids] td[name=label]")
    assert cell == {"element": "column", "name": "line_ids.label", "label": "Piece"}  # the header, not "Ruby"


def test_a_column_and_a_cell_of_a_list(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    assert zone_at(page, ".o_list_renderer th[data-name=weight]")["label"] == "Weight"
    cell = zone_at(page, ".o_list_renderer td[name=secret]")
    assert cell == {"element": "column", "name": "secret", "label": "Secret code"}


def test_the_parts_of_a_list(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    part = {"element": "zone", "label": None}  # their words are the module's, never their text
    assert zone_at(page, "tbody .o_list_record_selector") == {**part, "name": "web.row"}
    assert zone_at(page, ".o_list_renderer tfoot") == {**part, "name": "web.totals"}
    assert zone_at(page, ".o_searchview input") == {**part, "name": "web.search"}
    assert zone_at(page, ".o_pager_counter") == {**part, "name": "web.pager"}
    # with one page, Odoo draws "Next" so that the pointer goes through it: it is found all the same
    assert zone_at(page, ".o_pager_next", within=True) == {
        "element": "button",
        "name": None,
        "label": "Next",
        "within": [["zone", "web.pager", None]],
    }
    # the button of a view is said by its tooltip: "Kanban" in Odoo 18, "Kanban View" later
    switch = zone_at(page, ".o_cp_switch_buttons button.o_kanban")
    assert (switch["element"], switch["name"]) == ("button", None)
    assert switch["label"].startswith("Kanban")


def test_the_header_of_a_group_of_a_list(signed_in):
    admin("screen.remark", "create", {"record_type": "remark.probe", "view": "list", "field": "weight"})
    page = signed_in("reader")
    # the remarks come as a flat list: grouped by place, as the person groups them
    open_screen(page, "action-screen_remark.action_screen_remark", ".o_list_view .o_data_row")
    page.click(".o_searchview_dropdown_toggler")
    page.click(".o_group_by_menu .o_menu_item:text-is('Place')")
    page.wait_for_selector(".o_group_header")
    assert zone_at(page, ".o_group_header .o_group_name") == {"element": "zone", "name": "web.group", "label": None}


def test_the_path_at_the_top(signed_in):
    page = signed_in()
    open_lot(page)
    found = zone_at(page, ".o_breadcrumb .o_last_breadcrumb_item")
    assert found == {"element": "zone", "name": "web.breadcrumb", "label": None}  # never "LOT-001"


def test_a_card_of_a_kanban(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe?view_type=kanban", ".o_kanban_record")
    # Odoo draws the fields of a card without their names: a card is a card, never its values
    assert zone_at(page, ".o_kanban_record") == {"element": "zone", "name": "web.card", "label": None}
    assert zone_at(page, ".o_kanban_header_title") == {"element": "zone", "name": "web.kanban_column", "label": None}


def test_the_parts_have_the_words_of_the_module(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe?view_type=kanban", ".o_kanban_record")
    turn_on(page)
    hover(page, ".o_kanban_record")
    assert page.inner_text(".o_screen_remark_tag_label") == "A card"


def test_an_app_of_the_menu(signed_in):
    page = signed_in()
    open_lot(page)
    found = zone_at(page, ".o_menu_sections [data-menu-xmlid='remark_probe.menu_probe_workshop']")
    assert found == {"element": "menu", "name": "remark_probe.menu_probe_workshop", "label": "Workshop"}


def test_the_top_bar(signed_in):
    page = signed_in()
    open_lot(page)
    # a button of the bar is said by what its maker wrote about it, never by the name it shows
    assert zone_at(page, ".o_navbar_apps_menu button", within=True) == {
        "element": "button",
        "name": None,
        "label": "Home Menu",
        "within": [["zone", "web.navbar", None]],
    }
    assert zone_at(page, ".o_user_menu") == {"element": "zone", "name": "web.user_menu", "label": None}
    assert zone_at(page, ".o_switch_company_menu") == {"element": "zone", "name": "web.company", "label": None}


def test_inside_a_dialog(signed_in):
    page = signed_in()
    open_lot(page)
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts]")
    assert zone_at(page, ".o_dialog .o_field_widget[name=parts] input")["label"] == "Parts"
    assert zone_at(page, ".o_dialog button[name=action_apply]")["name"] == "action_apply"
    title = page.evaluate(
        """() => odoo.loader.modules.get("@screen_remark/zone").dialogOf(document.querySelector(".o_dialog input"))"""
    )
    assert title == "Split the lot"


def test_the_dialog_itself_is_outlined(signed_in):
    page = signed_in()
    open_lot(page)
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts]")
    assert zone_at(page, ".o_dialog .modal-title") == {"element": "screen", "name": None, "label": None}
    turn_on(page)
    hover(page, ".o_dialog .modal-title")
    box = outline_of(page)
    dialog = page.locator(".o_dialog .modal-content").bounding_box()
    assert dialog["width"] > 100 and dialog["height"] > 100
    assert abs(box["left"] - dialog["x"]) < 1.5 and abs(box["bottom"] - (dialog["y"] + dialog["height"])) < 1.5


def test_a_screen_a_suite_draws_itself(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    # found by their label only: a button, a field, with no name
    assert zone_at(page, ".o_probe_weigh") == {"element": "button", "name": None, "label": "Weigh"}
    assert zone_at(page, ".o_probe_code") == {"element": "field", "name": None, "label": "Stone code"}
    assert zone_at(page, ".o_probe_post h3") == {"element": "zone", "name": "workshop.post", "label": "Post 4"}
    assert zone_at(page, ".o_probe_workshop > h2")["element"] == "screen"


def test_inside_a_zone_a_suite_named(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    # the button is the button; the zone says where it is
    assert zone_at(page, ".o_probe_take", within=True) == {
        "element": "button",
        "name": None,
        "label": "Take the next",
        "within": [["zone", "workshop.queue", "Queue of lots"]],
    }
    # its text, its heading and what is left blank are the zone
    queue = {"element": "zone", "name": "workshop.queue", "label": "Queue of lots"}
    assert zone_at(page, ".o_probe_queue p") == queue
    assert zone_at(page, ".o_probe_queue h3") == queue


def test_no_value_is_ever_a_label(signed_in):
    page = signed_in()
    open_lot(page)
    # what the probe shows that is not a label: values, names of records, of the person, of the company
    values = [
        "NEVER-IN-A-LABEL",
        "LOT-001",
        "12.5",
        "Ruby",
        "3.00",
        "Draft",
        "Wan Worker",
        "odoo_screen_test",
        "My Company",
        "VALUE-NEXT-TO",
        "OPTION-VALUE",
        "GEM-CO",
    ]

    def check(what):
        labels = labels_of(page, "body *")
        assert labels, what
        said = [label for label in labels if any(value in label for value in values)]
        assert said == [], f"{what}: {said}"

    check("the form, its top bar and its path")
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    check("the list, its search, its pager and its totals")
    open_screen(page, "action-remark_probe.action_probe?view_type=kanban", ".o_kanban_record")
    check("the board")
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_code")
    check("a screen a suite draws itself")


def test_labels_drawn_beside_their_fields(signed_in):
    """A screen in absolute positions: the label on the left, or just above; never a value nearby."""
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_grid")
    assert zone_at(page, ".o_probe_supplier") == {"element": "field", "name": None, "label": "Supplier"}
    assert zone_at(page, ".o_probe_date") == {"element": "field", "name": None, "label": "Order Date"}
    assert zone_at(page, ".o_probe_nolabel") == {"element": "field", "name": None, "label": None}
    # the words of a right-aligned label beside it win over a mark just above
    assert zone_at(page, ".o_probe_weight")["label"] == "Weight"


def test_a_label_drawn_beside_its_field_is_the_field(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_grid")
    supplier = {"element": "field", "name": None, "label": "Supplier"}
    assert zone_at(page, ".o_probe_label:text-is('Supplier')") == supplier
    assert zone_at(page, ".o_probe_label:text-is('Order Date')")["label"] == "Order Date"
    assert zone_at(page, "label[for=probe_code]") == {"element": "field", "name": None, "label": "Stone code"}
    # a mark that is the label of nothing is not a field
    assert zone_at(page, ".o_probe_label:text-is('#')")["element"] == "screen"
    turn_on(page)
    hover(page, ".o_probe_label:text-is('Supplier')")
    box = outline_of(page)
    label = page.locator(".o_probe_label:text-is('Supplier')").bounding_box()
    field = page.locator(".o_probe_supplier").bounding_box()
    assert abs(box["left"] - label["x"]) < 1.5 and abs(box["right"] - (field["x"] + field["width"])) < 1.5


def test_a_label_wrapping_its_field_is_read_without_the_field(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_department_select")
    department = {"element": "field", "name": None, "label": "Department"}
    assert zone_at(page, ".o_probe_department_select") == department
    # pointed at by the words of the label, it is the same field
    box = page.locator(".o_probe_department").bounding_box()
    found = page.evaluate(
        """([x, y]) => {
            const z = odoo.loader.modules.get("@screen_remark/zone").zoneAt(x, y);
            return z && { element: z.element, name: z.name, label: z.label };
        }""",
        [box["x"] + 10, box["y"] + 8],
    )
    assert found == department
