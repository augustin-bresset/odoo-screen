"""Go there: the screen of a remark opens with the thing it points at outlined, and a point where the click was."""

from conftest import URL, admin, centre, lot_id, open_lot, open_screen, point, remarks_of, turn_on

SPOT = ".o_screen_remark_spot"
DOT = ".o_screen_remark_dot"
NOTE = ".o_screen_remark_spot_note"


def lot_url():
    return f"/odoo/action-remark_probe.action_probe/{lot_id()}"


def send(page, selector):
    """A remark on `selector`, clicked at its centre: where the click was, on the screen."""
    turn_on(page)
    point(page, selector)
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
    return centre(page, selector)


def go_from_my_remarks(page):
    page.click(".o_screen_remark_mine_toggle")
    page.locator(".o_screen_remark_mine_item").first.get_by_role("button", name="Go there").click()


def box_of(page, selector):
    return page.locator(selector).first.bounding_box()


def inside(outer, inner, margin=4):
    return (
        inner["x"] >= outer["x"] - margin
        and inner["y"] >= outer["y"] - margin
        and inner["x"] + inner["width"] <= outer["x"] + outer["width"] + margin
        and inner["y"] + inner["height"] <= outer["y"] + outer["height"] + margin
    )


def dot_centre(page):
    box = box_of(page, DOT)
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def test_the_thing_is_found_in_its_tab_with_a_point_where_it_was_clicked(signed_in):
    page = signed_in()
    open_lot(page)
    page.click(".o_notebook_headers .nav-link:text-is('Notes')")
    page.wait_for_selector(".o_field_widget[name=note]")
    clicked = send(page, ".o_field_widget[name=note]")
    assert remarks_of("worker")[0]["at_x"] > 0  # where in the thing, kept

    # elsewhere, then back by "Go there": the tab Pieces is the one a form opens on
    open_screen(page, "action-remark_probe.action_probe", ".o_list_view")
    go_from_my_remarks(page)
    page.wait_for_selector(SPOT)
    assert page.url.endswith(f"/{lot_id()}")
    assert page.locator(".o_notebook_headers .nav-link.active").inner_text() == "Notes"
    assert inside(box_of(page, SPOT), box_of(page, ".o_field_widget[name=note]"))
    x, y = dot_centre(page)
    assert abs(x - clicked[0]) <= 3 and abs(y - clicked[1]) <= 3, ((x, y), clicked)
    assert not page.locator(NOTE).count()

    # the page is not in the way: a click reaches it, and Escape takes the spot away
    page.click(".o_notebook_headers .nav-link:text-is('Pieces')")
    page.wait_for_selector(".o_field_widget[name=line_ids]")
    page.keyboard.press("Escape")
    page.wait_for_selector(SPOT, state="detached")


def test_a_column_of_a_list_in_a_form(signed_in):
    page = signed_in()
    open_lot(page)
    send(page, ".o_field_widget[name=line_ids] tr.o_data_row td[name=amount]")
    page.reload()
    page.wait_for_selector(".o_form_view .o_field_widget[name=weight]")
    go_from_my_remarks(page)
    page.wait_for_selector(SPOT)
    header = ".o_field_widget[name=line_ids] th[data-name=amount]"
    assert inside(box_of(page, SPOT), box_of(page, header))
    assert "Amount" in page.inner_text(SPOT)
    assert not page.locator(DOT).count()  # the cell clicked is not the header shown: no point


def test_those_who_answer_go_there_from_the_remark(signed_in):
    made = admin(
        "screen.remark",
        "create",
        {
            "record_type": "remark.probe",
            "view": "form",
            "element": "button",
            "field": "action_confirm",
            "label": "Confirm",
            "url": lot_url(),
        },
    )
    page = signed_in("reader")
    open_screen(page, f"action-screen_remark.action_screen_remark/{made}", ".o_form_view button[name=action_go]")
    page.click(".o_form_view button[name=action_go]")
    page.wait_for_selector(SPOT)
    assert page.url.endswith(f"/{lot_id()}")
    assert inside(box_of(page, SPOT), box_of(page, "button[name=action_confirm]"))
    assert not page.locator(DOT).count()  # made without a click kept: the outline only


def test_what_cannot_be_shown_is_said(signed_in):
    page = signed_in("reader")
    page.goto(f"{URL}/odoo/action-remark_probe.action_probe?view_type=kanban")
    page.wait_for_selector(".o_kanban_record")
    remarks = {
        # a card: which one is not kept, only where the cards are
        "card": {"view": "kanban", "element": "zone", "field": "web.card", "url": page.url.removeprefix(URL)},
        "dialog": {"view": "form", "element": "field", "field": "parts", "dialog": "Split", "url": lot_url()},
        "gone": {"view": "form", "element": "button", "field": "action_gone", "label": "Gone", "url": lot_url()},
    }
    made = {key: admin("screen.remark", "create", {"record_type": "remark.probe", **v}) for key, v in remarks.items()}

    def go(key):
        open_screen(page, f"action-screen_remark.action_screen_remark/{made[key]}", "button[name=action_go]")
        page.click("button[name=action_go]")
        page.wait_for_selector(NOTE, timeout=15000)
        return page.inner_text(NOTE)

    assert "not kept" in go("card")
    assert inside(box_of(page, SPOT), box_of(page, ".o_kanban_record"))
    assert not page.locator(DOT).count()
    assert "Split" in go("dialog")
    assert not page.locator(SPOT).count()
    assert "Gone" in go("gone")
    assert not page.locator(SPOT).count()
    page.click(f"{NOTE} button")
    page.wait_for_selector(NOTE, state="detached")
