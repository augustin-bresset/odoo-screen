"""The values the page showed, kept with the remark as text."""

from conftest import centre, open_lot, remarks_of, turn_on


def send_on(page, selector):
    turn_on(page)
    page.mouse.click(*centre(page, selector))
    page.wait_for_selector(".o_screen_remark_panel")
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
    return remarks_of("worker")[0]["screen_values"]


def test_the_fields_and_the_line_pointed_at_are_kept(signed_in):
    page = signed_in()
    open_lot(page)
    page.fill(".o_field_widget[name=weight] input", "123.45")
    page.evaluate(
        """() => {
            const secret = document.createElement("input");
            secret.type = "password";
            secret.value = "hunter2";
            secret.setAttribute("aria-label", "Key");
            document.querySelector(".o_form_sheet").append(secret);
        }"""
    )
    values = send_on(page, ".o_field_x2many .o_data_row td[name=amount]")
    assert "  Weight: 123.45" in values.split("\n")
    assert "Pieces" in values.split("\n")[0]  # the tab open
    assert "  Piece: Ruby" in values and "  Amount: 3.00 ←" in values
    assert "hunter2" not in values
    page.click(".o_screen_remark_mine_toggle")
    page.locator(".o_screen_remark_mine_item .o_screen_remark_values summary").first.click()
    assert "123.45" in page.locator(".o_screen_remark_mine_item pre").first.inner_text()
