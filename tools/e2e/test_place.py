"""Which screen a remark was made on (place.js), as the server keeps it."""

from conftest import lot_id, open_lot, open_screen, remark, remarks_of


def test_a_field_of_a_saved_record(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".o_field_widget[name=weight] input")
    kept = remarks_of("worker")[0]
    assert kept["screen"] == "remark_probe.action_probe"
    assert kept["menu"] == "remark_probe.menu_probe_root"
    assert (kept["record_type"], kept["record"], kept["view"]) == ("remark.probe", lot_id(), "form")
    assert (kept["element"], kept["field"], kept["label"]) == ("field", "weight", "Weight")
    assert kept["url"].startswith("/odoo/action-") and kept["url"].endswith(f"/{lot_id()}")
    assert not kept["dialog"]


def test_a_field_named_by_the_server(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".oe_title .o_field_widget[name=name]")
    assert remarks_of("worker")[0]["label"] == "Lot"


def test_a_new_record_has_no_number(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe/new", ".o_field_widget[name=weight] input")
    remark(page, ".o_field_widget[name=weight] input")
    kept = remarks_of("worker")[0]
    assert (kept["view"], kept["record"]) == ("form", 0)


def test_a_list(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer th[data-name=weight]")
    remark(page, ".o_list_renderer th[data-name=weight]")
    kept = remarks_of("worker")[0]
    assert (kept["view"], kept["record"], kept["element"], kept["label"]) == ("list", 0, "column", "Weight")


def test_a_screen_a_suite_draws_itself(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    remark(page, ".o_probe_weigh")
    kept = remarks_of("worker")[0]
    assert (kept["screen"], kept["view"], kept["record_type"]) == ("remark_probe.action_workshop", "client", False)
    assert (kept["element"], kept["field"], kept["label"]) == ("button", False, "Weigh")


def test_what_is_around_is_kept(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".o_field_widget[name=line_ids] th[data-name=amount]")
    kept = remarks_of("worker")[0]
    assert (kept["element"], kept["field"], kept["label"]) == ("column", "line_ids.amount", "Amount")
    assert (kept["within"], kept["within_label"]) == ("tab:pieces,field:line_ids", "Pieces")
    assert kept["place"] == "remark.probe / form / line_ids.amount"

    remark(page, ".o_notebook_headers .nav-link[name=notes]")
    kept = remarks_of("worker")[0]
    assert (kept["element"], kept["field"], kept["label"], kept["within"]) == ("tab", "notes", "Notes", False)

    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    remark(page, ".o_probe_take")
    kept = remarks_of("worker")[0]
    assert (kept["element"], kept["field"], kept["label"]) == ("button", False, "Take the next")
    assert (kept["within"], kept["within_label"]) == ("zone:workshop.queue", "Queue of lots")
    # without a name of its own, it is placed by the zone around it
    assert kept["place"] == "remark_probe.action_workshop / client / zone:workshop.queue / Take the next"


def test_a_part_of_a_screen_of_odoo(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    remark(page, ".o_pager_counter")
    kept = remarks_of("worker")[0]
    # named by the module, in the words of the module
    assert (kept["element"], kept["field"], kept["label"]) == ("zone", "web.pager", "The page numbers")
    assert kept["place"] == "remark.probe / list / web.pager"


def test_the_screen_itself(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    remark(page, ".o_probe_workshop > h2")
    kept = remarks_of("worker")[0]
    assert (kept["element"], kept["label"]) == ("screen", "Workshop")


def test_inside_a_dialog(signed_in):
    page = signed_in()
    open_lot(page)
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts] input")
    remark(page, ".o_dialog .o_field_widget[name=parts] input")
    kept = remarks_of("worker")[0]
    assert kept["dialog"] == "Split the lot"
    assert (kept["field"], kept["label"], kept["record"]) == ("parts", "Parts", 0)
