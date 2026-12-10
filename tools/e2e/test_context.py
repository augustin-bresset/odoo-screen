"""What a screen says it shows: kept with the remark, and shown again by "Go there"."""

from conftest import centre, open_screen, remarks_of, turn_on


def remark_the_second_check(page):
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    page.click(".o_probe_lot_2")
    page.click(".o_probe_tab_costs")
    page.wait_for_selector(".o_probe_costs")
    turn_on(page)
    page.mouse.click(*centre(page, ".o_probe_check_2"))
    page.wait_for_selector(".o_screen_remark_panel")


def send(page):
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
    return remarks_of("worker")[0]


def test_the_remark_says_what_the_screen_showed(signed_in):
    page = signed_in()
    remark_the_second_check(page)
    sentence = page.inner_text(".o_screen_remark_sentence")
    assert sentence == "The button Check, on Workshop (Lot L2 › costs › Line 2)"
    kept = send(page)
    assert kept["screen_context"] == "Lot L2 › costs › Line 2"
    assert kept["screen_state"] == '{"probe.workshop":{"lot":2,"tab":"costs"}}'


def test_go_there_has_the_screen_show_it_again(signed_in):
    page = signed_in()
    remark_the_second_check(page)
    send(page)
    page.click(".o_screen_remark_mine_toggle")
    page.locator(".o_screen_remark_mine_item button").first.click()
    page.wait_for_selector(".o_screen_remark_spot", state="visible", timeout=15000)
    assert page.get_attribute(".o_probe_workshop", "data-remark-where") == "Lot L2 › costs"
    assert page.locator(".o_probe_costs").count() == 1
    assert page.evaluate("sessionStorage.getItem('screen_remark:restore')") is None


def test_a_record_that_does_not_come_back_is_said(signed_in):
    page = signed_in()
    remark_the_second_check(page)
    kept = send(page)
    # as if the lot had been deleted since
    page.evaluate(
        """(url) => {
            const spot = {url, element: "button", label: "Check", screen_context: "Lot L9",
                          screen_state: {"probe.workshop": {lot: 9, tab: "costs"}}};
            sessionStorage.setItem("screen_remark:go", JSON.stringify(spot));
            sessionStorage.setItem("screen_remark:restore", JSON.stringify(spot.screen_state));
            window.location.assign(url);
        }""",
        kept["url"],
    )
    page.wait_for_selector(".o_screen_remark_spot_note", timeout=40000)
    assert "did not come back to what it showed then: Lot L9" in page.inner_text(".o_screen_remark_spot_note")
    assert page.locator(".o_screen_remark_spot").count() == 0


def test_go_there_shows_a_thing_of_a_window_the_screen_opens_again(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    page.click(".o_probe_lot_2")
    page.wait_for_selector(".o_probe_workshop[data-remark-state]")
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_probe_prices")
    turn_on(page)
    page.mouse.click(*centre(page, ".o_probe_margin"))
    page.wait_for_selector(".o_screen_remark_panel")
    kept = send(page)
    assert (kept["dialog"], kept["element"], kept["label"]) == ("Product Prices.", "field", "Margin")
    page.click(".o_probe_close_prices")
    page.click(".o_screen_remark_mine_toggle")
    page.locator(".o_screen_remark_mine_item button").first.click()
    page.wait_for_selector(".o_screen_remark_spot", state="visible", timeout=15000)
    assert page.locator(".o_probe_prices").count() == 1
    spot, field = page.locator(".o_screen_remark_spot").bounding_box(), page.locator(".o_probe_margin").bounding_box()
    assert spot["x"] <= field["x"] and spot["x"] + spot["width"] >= field["x"] + field["width"]
    assert not page.locator(".o_screen_remark_spot_note").count()
