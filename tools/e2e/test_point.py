"""Two modes of pointing that know nothing of each other (screen_point): one is on at a time.

The second mode is added by the test, as a module would add its own from its service.
"""

from conftest import centre, hover, open_lot, turn_on

WEIGHT = ".o_field_widget[name=weight] input"
# A mode with no panel and no button in the bar: what it is told is kept on the page.
SECOND_MODE = """() => {
    const pointing = odoo.__WOWL_DEBUG__.root.env.services.screen_point;
    window.probeMode = { started: 0, stopped: 0, opened: [] };
    pointing.add({
        name: "probe_info",
        hint: "Point at what you wonder about.",
        here: "What is this?",
        word: "Info",
        icon: "info",
        areas: false,
        onStart: () => window.probeMode.started++,
        onStop: () => window.probeMode.stopped++,
        onOpen: (zone) => window.probeMode.opened.push(zone.label),
    });
}"""
START = "() => odoo.__WOWL_DEBUG__.root.env.services.screen_point.start('probe_info')"


def body_classes(page):
    return (page.get_attribute("body", "class") or "").split()


def test_a_mode_turned_on_turns_the_other_off(signed_in):
    page = signed_in()
    open_lot(page)
    page.evaluate(SECOND_MODE)
    turn_on(page)
    page.evaluate(START)
    page.wait_for_selector(".o_probe_info_band")
    assert page.locator(".o_screen_remark_band").count() == 0
    assert page.inner_text(".o_probe_info_band").startswith("Point at what you wonder about.")
    classes = body_classes(page)
    assert "o_probe_info_on" in classes and "o_screen_point_on" in classes and "o_screen_remark_on" not in classes
    # it points as the other does, with its own classes, and is told what was chosen
    hover(page, WEIGHT)
    assert page.inner_text(".o_probe_info_tag").startswith("Weight")
    page.mouse.click(*centre(page, WEIGHT))
    page.wait_for_function("() => window.probeMode.opened.length === 1")
    assert page.evaluate("() => window.probeMode") == {"started": 1, "stopped": 0, "opened": ["Weight"]}
    assert page.locator(".o_screen_remark_panel").count() == 0  # the panel of remarking is not its own
    # the button of remarking turns it off
    page.click(".o_screen_remark_toggle")
    page.wait_for_selector(".o_screen_remark_band")
    assert page.locator(".o_probe_info_band").count() == 0
    assert page.evaluate("() => window.probeMode.stopped") == 1
    assert "o_probe_info_on" not in body_classes(page)


def test_a_mode_without_a_button_in_the_bar_floats_its_own(signed_in):
    page = signed_in()
    open_lot(page)
    page.evaluate(SECOND_MODE)
    page.wait_for_selector(".o_probe_info_float")
    assert page.inner_text(".o_probe_info_float").strip() == "Info"
    assert page.locator(".o_screen_remark_float").count() == 0  # its button of the bar is reached
    page.click(".o_probe_info_float")
    page.wait_for_selector(".o_probe_info_band")
    # it asked for no areas: a press that moves draws none
    box = page.locator(".o_form_sheet").bounding_box()
    page.mouse.move(box["x"] + 20, box["y"] + 20)
    page.mouse.down()
    page.mouse.move(box["x"] + 200, box["y"] + 120, steps=5)
    assert not page.is_visible(".o_probe_info_area")
    page.mouse.up()
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.wait_for_selector(".o_probe_info_band", state="detached")
