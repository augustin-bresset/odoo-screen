"""A remark made in a window that covers the navbar: Odoo's dialog, or one a screen draws itself."""

from conftest import open_screen, remark, remarks_of


def open_workshop(page):
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")


def test_a_modal_the_screen_draws(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_probe_prices .o_probe_margin")
    remark(page, ".o_probe_prices .o_probe_margin", text="The margin is wrong")
    kept = remarks_of("worker")[0]
    assert kept["dialog"] == "Product Prices."
    assert (kept["element"], kept["label"], kept["text"]) == ("field", "Margin", "The margin is wrong")
    assert kept["screen"] == "remark_probe.action_workshop"
    # the window is still open: nothing of the remark reached it
    assert page.locator(".o_probe_prices").count() == 1


def test_the_modal_itself(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_probe_prices .modal-title")
    remark(page, ".o_probe_prices .modal-title")
    kept = remarks_of("worker")[0]
    assert (kept["element"], kept["label"], kept["dialog"]) == ("screen", "Product Prices.", "Product Prices.")


def test_a_layer_fixed_on_the_whole_screen(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_models")
    page.wait_for_selector(".o_probe_models .o_probe_pick")
    remark(page, ".o_probe_models .o_probe_pick")
    kept = remarks_of("worker")[0]
    assert kept["dialog"] == "Models"
    assert (kept["element"], kept["label"]) == ("button", "Pick")
    assert page.locator(".o_probe_models").count() == 1


def test_a_dialog_of_odoo_on_a_screen_a_suite_draws(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_dialog")
    page.wait_for_selector(".o_dialog .o_probe_count")
    remark(page, ".o_dialog .o_probe_count", text="Counted twice")
    kept = remarks_of("worker")[0]
    assert kept["dialog"] == "Tally of the day"
    assert (kept["element"], kept["label"], kept["text"]) == ("button", "Count again", "Counted twice")


def test_no_floating_button_while_the_systray_is_reachable(signed_in):
    page = signed_in()
    open_workshop(page)
    page.wait_for_timeout(600)
    assert not page.locator(".o_screen_remark_float").count()
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_screen_remark_float")
    page.click(".o_probe_prices .o_probe_close_prices")
    page.wait_for_selector(".o_screen_remark_float", state="detached")
