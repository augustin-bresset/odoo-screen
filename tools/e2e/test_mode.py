"""The mode: nothing reaches Odoo while it is on, and it ends when it should."""

from conftest import admin, centre, lot_id, open_lot, open_screen, point, turn_on


def state_of_lot():
    return admin("remark.probe", "read", [lot_id()], ["state"])[0]["state"]


def test_a_click_points_and_never_acts(signed_in):
    admin("remark.probe", "write", [lot_id()], {"state": "draft"})
    page = signed_in()
    open_lot(page)
    turn_on(page)
    point(page, "button[name=action_confirm]")
    page.wait_for_timeout(500)
    assert state_of_lot() == "draft"
    assert page.inner_text(".o_screen_remark_sentence").startswith("The button Confirm")


def test_out_of_the_mode_the_page_works_as_without_it(signed_in):
    admin("remark.probe", "write", [lot_id()], {"state": "draft"})
    page = signed_in()
    open_lot(page)
    page.click("button[name=action_confirm]")
    page.wait_for_timeout(800)
    assert state_of_lot() == "confirmed"
    admin("remark.probe", "write", [lot_id()], {"state": "draft"})


def test_a_dropdown_does_not_open(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    x, y = centre(page, ".o_user_menu button, .o_user_menu")
    page.mouse.click(x, y)
    page.wait_for_timeout(300)
    assert not page.locator(".o_user_menu .dropdown-menu, .o-dropdown--menu").is_visible()


def test_a_bare_button_of_a_suite_does_nothing(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_weigh")
    turn_on(page)
    point(page, ".o_probe_weigh")
    assert page.inner_text(".o_probe_weighed") == "0"


def test_escape_closes_the_panel_then_the_mode(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    point(page, ".o_field_widget[name=weight] input")
    page.keyboard.press("Escape")
    page.wait_for_selector(".o_screen_remark_panel", state="detached", timeout=3000)
    assert page.locator(".o_screen_remark_band").count() == 1
    page.keyboard.press("Escape")
    page.wait_for_selector(".o_screen_remark_band", state="detached", timeout=3000)
    assert "o_screen_remark_on" not in (page.get_attribute("body", "class") or "")


def test_the_outline_follows_the_zone(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    x, y = centre(page, ".o_field_widget[name=weight] input")
    page.mouse.move(x, y)
    page.wait_for_timeout(200)

    def rects():
        return page.evaluate(
            """() => {
                const o = document.querySelector(".o_screen_remark_outline").getBoundingClientRect();
                const z = document.querySelector(".o_field_widget[name=weight]").getBoundingClientRect();
                return [o.top + 3, z.top, o.height - 6, z.height];
            }"""
        )

    outline_top, zone_top, outline_height, zone_height = rects()
    assert abs(outline_top - zone_top) < 1.5 and abs(outline_height - zone_height) < 1.5
    page.evaluate("() => { document.querySelector('.o_content').scrollTop = 40; window.scrollBy(0, 40); }")
    page.wait_for_timeout(200)
    outline_top, zone_top, _, _ = rects()
    assert abs(outline_top - zone_top) < 1.5
    assert page.inner_text(".o_screen_remark_tag").startswith("Weight")


def test_by_touch_a_first_tap_shows_a_second_opens(signed_in):
    page = signed_in(touch=True)
    open_lot(page)
    page.tap(".o_screen_remark_toggle")
    page.wait_for_selector(".o_screen_remark_band")
    x, y = centre(page, ".o_field_widget[name=weight] input")
    page.touchscreen.tap(x, y)
    page.wait_for_selector(".o_screen_remark_here")
    assert page.locator(".o_screen_remark_panel").count() == 0
    page.tap(".o_screen_remark_here")
    page.wait_for_selector(".o_screen_remark_panel")
    assert page.inner_text(".o_screen_remark_sentence").startswith("The field Weight")


def test_a_change_of_screen_ends_the_mode(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    page.click(".o_list_renderer td[name=secret]")
    page.wait_for_selector(".o_form_view .o_field_widget[name=weight]")
    turn_on(page)
    page.go_back()
    page.wait_for_selector(".o_list_renderer, .o_kanban_renderer", timeout=10000)
    page.wait_for_selector(".o_screen_remark_band", state="detached", timeout=3000)
