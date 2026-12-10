"""The screen of those who answer: each remark says where, when and where it stands, at a glance."""

import re

from conftest import admin, open_screen

ORIGIN = "Lot (List) \u203a Origin"  # the place as the reader reads it: the screen, then the field
WEIGHT = "Lot (Kanban) \u203a Weight"
HOUR = re.compile(r"\d{1,2}:\d{2}")


def test_the_list_says_the_place_the_time_and_the_state(signed_in):
    made = admin("screen.remark", "create", {"record_type": "remark.probe", "view": "list", "field": "origin"})
    page = signed_in("reader")
    open_screen(page, "action-screen_remark.action_screen_remark", ".o_list_view .o_data_row")
    assert not page.locator(".o_group_header").count()  # nothing to unfold
    first = page.locator(".o_data_row").first  # newest first
    assert first.locator("td[name=place_id]").inner_text() == ORIGIN
    assert HOUR.search(first.locator("td[name=time]").inner_text())  # the date, and the hour
    assert first.locator("td[name=state]").inner_text() == "Received"
    assert "remark.probe" not in page.inner_text(".o_list_view")  # the names stay in the hidden columns
    # those dealt with are left out, until asked for
    shown = page.locator(f"td[name=place_id]:text-is('{ORIGIN}')").count()
    admin("screen.remark", "action_done", [made], answer="Done.")
    page.reload()
    page.wait_for_selector(".o_list_view")
    page.wait_for_timeout(300)
    assert page.locator(f"td[name=place_id]:text-is('{ORIGIN}')").count() == shown - 1


def test_a_card_says_the_place_and_the_date(signed_in):
    admin("screen.remark", "create", {"record_type": "remark.probe", "view": "kanban", "field": "weight"})
    page = signed_in("reader")
    open_screen(page, "action-screen_remark.action_screen_remark?view_type=kanban", ".o_kanban_record")
    card = page.locator(f".o_kanban_record:has-text('{WEIGHT}')").first
    assert card.count()
    assert HOUR.search(card.inner_text())
