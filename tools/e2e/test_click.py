"""Click: what was pointed at gets its click, as without the mode, and the mode stays on."""

from conftest import open_lot, open_screen, point, remarks_of, turn_on


def open_workshop(page):
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")


def click_through(page, selector):
    """With the mode on: point at `selector`, then Click in the panel."""
    point(page, selector)
    page.click(".o_screen_remark_click")
    page.wait_for_selector(".o_screen_remark_panel", state="detached")


def still_on(page):
    page.wait_for_timeout(300)
    return page.locator(".o_screen_remark_band").count() == 1


def send(page, text=""):
    if text:
        page.fill(".o_screen_remark_panel textarea", text)
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")


def test_a_window_opened_by_click_receives_a_remark(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    made = len(remarks_of("worker"))
    click_through(page, ".o_probe_open_prices")
    page.wait_for_selector(".o_probe_prices .o_probe_margin")
    assert still_on(page)
    point(page, ".o_probe_prices .o_probe_margin")
    send(page, "The margin is wrong")
    kept = remarks_of("worker")
    assert len(kept) == made + 1  # Click sent nothing
    assert (kept[0]["dialog"], kept[0]["label"], kept[0]["text"]) == ("Product Prices.", "Margin", "The margin is wrong")


def test_a_dialog_of_odoo_opened_by_click_receives_a_remark(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    click_through(page, ".o_probe_open_dialog")
    page.wait_for_selector(".o_dialog .o_probe_count")
    assert still_on(page)
    point(page, ".o_dialog .o_probe_count")
    send(page)
    kept = remarks_of("worker")[0]
    assert (kept["dialog"], kept["element"], kept["label"]) == ("Tally of the day", "button", "Count again")


def test_a_dialog_an_action_opens_then_its_own_button(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    click_through(page, "button[name=action_split]")  # the server answers with a window
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts] input")
    assert still_on(page)
    click_through(page, ".o_dialog footer button.btn-secondary")  # Cancel, a button of the dialog
    page.wait_for_selector(".o_dialog", state="detached")
    assert still_on(page)


def test_a_button_of_a_suite_a_tab_and_no_more(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    click_through(page, ".o_probe_weigh")
    page.wait_for_function("document.querySelector('.o_probe_weighed').textContent === '1'")
    # once: the mode stops the clicks that follow
    point(page, ".o_probe_weigh")
    page.keyboard.press("Escape")
    assert page.inner_text(".o_probe_weighed") == "1"
    assert still_on(page)

    open_lot(page)
    turn_on(page)
    click_through(page, ".o_notebook_headers .nav-link[name=notes]")
    page.wait_for_selector(".o_notebook_headers .nav-link[name=notes].active")
    assert still_on(page)


def test_a_line_of_a_list_and_a_link_open_their_screens(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    turn_on(page)
    click_through(page, ".o_data_row td[name=name]")
    page.wait_for_selector(".o_form_view .o_field_widget[name=weight]")
    assert still_on(page)  # a screen opened by Click keeps the mode
    click_through(page, ".o_breadcrumb a")  # the link back to the list
    page.wait_for_selector(".o_list_renderer td[name=secret]")
    assert still_on(page)


def test_a_line_without_a_name_in_a_window(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_probe_margin")
    # a table the screen draws itself, whose line opens on a click: nothing names it
    page.evaluate(
        """() => {
            const body = document.querySelector(".o_probe_prices .modal-body");
            body.insertAdjacentHTML("beforeend", '<table><tbody><tr><td class="o_probe_doc">DOC-1</td></tr></tbody></table>');
            body.querySelector("tr").addEventListener("click", (ev) => ev.currentTarget.classList.add("o_probe_opened"));
        }"""
    )
    turn_on(page)
    point(page, ".o_probe_doc")
    assert page.inner_text(".o_screen_remark_sentence") == "This screen: Product Prices."
    assert page.locator("tr.o_probe_opened").count() == 0
    page.click(".o_screen_remark_click")
    page.wait_for_selector("tr.o_probe_opened")
    assert still_on(page)


def test_what_was_typed_stays_a_draft(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    made = len(remarks_of("worker"))
    point(page, ".o_probe_weigh")
    page.fill(".o_screen_remark_panel textarea", "Weighed twice")
    page.click(".o_screen_remark_click")
    page.wait_for_function("document.querySelector('.o_probe_weighed').textContent === '1'")
    assert len(remarks_of("worker")) == made
    point(page, ".o_probe_weigh")
    assert page.input_value(".o_screen_remark_panel textarea") == "Weighed twice"
    assert page.locator(".o_screen_remark_note").count() == 1
