"""The panel: what it says, what it keeps, and that a remark is never lost in silence."""

from conftest import ADD_A_LINE, open_lot, open_screen, point, remark, remarks_of, turn_on


def test_a_remark_without_a_word(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".o_field_widget[name=weight] input")
    kept = remarks_of("worker")[0]
    assert (kept["text"], kept["blocking"]) == (False, False)


def test_words_and_whether_it_stops_them(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".o_field_widget[name=weight] input", text="The weight is asked twice", blocking=True)
    kept = remarks_of("worker")[0]
    assert (kept["text"], kept["blocking"]) == ("The weight is asked twice", True)
    assert page.locator(".o_screen_remark_band").count() == 0  # sending ends the mode


def sentence(page, selector):
    turn_on(page)
    point(page, selector)
    said = page.inner_text(".o_screen_remark_sentence")
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.wait_for_selector(".o_screen_remark_band", state="detached")
    return said


def test_the_sentence_says_what_was_pointed(signed_in):
    page = signed_in()
    open_lot(page)
    # the thing, what is around it in the page, the screen
    assert sentence(page, ".o_field_widget[name=weight] input") == "The field Weight, in Measures, on Lots"
    assert sentence(page, "label.o_form_label:text-is('Weight')") == "The field Weight, in Measures, on Lots"
    assert sentence(page, "button[name=action_confirm]") == "The button Confirm, on Lots"
    amount = ".o_field_widget[name=line_ids] th[data-name=amount]"
    assert sentence(page, amount) == "The column Amount, in Pieces, on Lots"
    assert sentence(page, ADD_A_LINE) == "The button Add a line, in Pieces, on Lots"
    assert sentence(page, ".o_notebook_headers .nav-link[name=notes]") == "The tab Notes, on Lots"
    assert sentence(page, ".o_horizontal_separator") == "Measures, on Lots"
    assert sentence(page, ".o_breadcrumb .o_last_breadcrumb_item") == "The path at the top, on Lots"
    # at the top of the screen the tag is drawn over the thing: the click must still reach it
    assert sentence(page, ".o_menu_sections [data-menu-xmlid='remark_probe.menu_probe_lots']") == "The menu Lots"
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    assert sentence(page, "tbody .o_list_record_selector") == "A line of the list, on Lots"
    assert sentence(page, ".o_pager_next") == "The button Next, in The page numbers, on Lots"
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")
    assert sentence(page, ".o_probe_workshop > h2") == "This screen: Workshop"
    assert sentence(page, ".o_probe_weigh") == "The button Weigh, on Workshop"
    assert sentence(page, ".o_probe_take") == "The button Take the next, in Queue of lots, on Workshop"
    assert sentence(page, ".o_probe_queue p") == "Queue of lots, on Workshop"
    assert sentence(page, ".o_probe_supplier") == "The field Supplier, on Workshop"
    assert sentence(page, ".o_probe_nolabel") == "A field, on Workshop"


def test_two_things_of_one_label_do_not_share_a_draft(signed_in):
    page = signed_in()
    open_screen(page, "action-remark_probe.action_probe", ".o_list_renderer td[name=secret]")
    turn_on(page)
    point(page, ".o_list_button_add")  # "New", a button of the list
    page.fill(".o_screen_remark_panel textarea", "About New on the list")
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    open_screen(page, "action-remark_probe.action_probe?view_type=kanban", ".o_kanban_record")
    turn_on(page)
    point(page, ".o-kanban-button-new")  # "New" again, on the board of the same screen
    assert page.input_value(".o_screen_remark_panel textarea") == ""


def test_in_a_dialog_the_sentence_names_it(signed_in):
    page = signed_in()
    open_lot(page)
    page.click("button[name=action_split]")
    page.wait_for_selector(".o_dialog .o_field_widget[name=parts] input")
    assert sentence(page, ".o_dialog .o_field_widget[name=parts] input") == "The field Parts, on Split the lot"


def test_a_failure_keeps_what_was_typed(signed_in):
    page = signed_in()
    open_lot(page)
    page.route("**/web/dataset/call_kw/screen.remark/create", lambda route: route.abort())
    turn_on(page)
    point(page, ".o_field_widget[name=weight] input")
    page.fill(".o_screen_remark_panel textarea", "Kept after a failure")
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_failed")
    assert page.input_value(".o_screen_remark_panel textarea") == "Kept after a failure"
    page.unroute("**/web/dataset/call_kw/screen.remark/create")
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
    assert remarks_of("worker")[0]["text"] == "Kept after a failure"


def test_a_draft_comes_back(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    point(page, ".o_field_widget[name=weight] input")
    page.fill(".o_screen_remark_panel textarea", "Typed, then the tab closed")
    page.reload()
    page.wait_for_selector(".o_form_view .o_field_widget[name=weight]")
    turn_on(page)
    point(page, ".o_field_widget[name=weight] input")
    assert page.input_value(".o_screen_remark_panel textarea") == "Typed, then the tab closed"
    assert page.locator(".o_screen_remark_note").count() == 1
    page.click(".o_screen_remark_panel .btn-secondary")  # Cancel forgets the draft
    point(page, ".o_field_widget[name=weight] input")
    assert page.input_value(".o_screen_remark_panel textarea") == ""


def test_a_narrow_screen_opens_a_sheet(signed_in):
    page = signed_in(width=420)
    open_lot(page)
    turn_on(page)
    point(page, ".o_field_widget[name=weight] input")
    assert "o_sheet" in page.get_attribute(".o_screen_remark_panel", "class")
