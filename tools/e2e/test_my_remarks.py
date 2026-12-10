"""My remarks: the author sees their own, and the answers."""

from conftest import admin, open_lot, remark, remarks_of


def test_the_answer_comes_back_to_its_author(signed_in):
    page = signed_in()
    open_lot(page)
    remark(page, ".o_field_widget[name=weight] input", text="Which unit?")
    kept = remarks_of("worker")[0]
    admin("screen.remark", "action_done", [kept["id"]], answer="Carats.", kind="unclear")

    page.reload()
    page.wait_for_selector(".o_screen_remark_count")
    assert page.inner_text(".o_screen_remark_count") == "1"
    page.click(".o_screen_remark_mine_toggle")
    page.wait_for_selector(".o_screen_remark_mine_item")
    first = page.locator(".o_screen_remark_mine_item").first
    assert "Carats." in first.inner_text()
    assert "Answered" in first.inner_text()
    page.wait_for_selector(".o_screen_remark_count", state="detached")


def test_nobody_sees_the_remarks_of_another(signed_in):
    reader = signed_in("reader")
    open_lot(reader)
    remark(reader, "button[name=action_confirm]", text="Only mine")
    page = signed_in("worker")
    open_lot(page)
    page.click(".o_screen_remark_mine_toggle")
    page.wait_for_selector(".o_screen_remark_mine_body p, .o_screen_remark_mine_item")
    page.wait_for_timeout(300)
    assert "Only mine" not in page.inner_text(".o_screen_remark_mine_body")
