"""A press that moves draws an area: what holds it, what is inside, and the way back."""

from conftest import centre, open_lot, open_screen, remarks_of, turn_on


def open_workshop(page):
    open_screen(page, "action-remark_probe.action_workshop", ".o_probe_workshop")


def box(page, selector):
    found = page.locator(selector).first.bounding_box()
    assert found, f"{selector} is not on the screen"
    return found


def drag(page, start, end):
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=5)
    page.mouse.up()


def around(page, selector, margin=4):
    """The two corners of a rectangle around `selector`."""
    b = box(page, selector)
    return (b["x"] - margin, b["y"] - margin), (b["x"] + b["width"] + margin, b["y"] + b["height"] + margin)


def send(page):
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
    return remarks_of("worker")[0]


def test_an_area_says_its_part_and_what_is_inside(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    start, end = around(page, ".o_probe_take")
    drag(page, start, end)
    page.wait_for_selector(".o_screen_remark_panel")
    sentence = page.inner_text(".o_screen_remark_sentence")
    assert sentence == "An area of Queue of lots, on Workshop: Take the next"
    assert page.locator(".o_screen_remark_click").count() == 0
    kept = send(page)
    assert (kept["element"], kept["field"], kept["covers_label"]) == ("zone", "workshop.queue", "Take the next")
    assert 0 <= kept["at_x"] < kept["to_x"] <= 1
    assert 0 <= kept["at_y"] < kept["to_y"] <= 1


def test_a_wide_field_counts_by_its_label(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    code = box(page, "label[for=probe_code]")
    select = box(page, ".o_probe_department_select")
    # the left of the screen only: the middles of the fields, as wide as it, stay outside
    drag(page, (code["x"] - 4, code["y"] - 4), (code["x"] + 300, select["y"] + select["height"] + 4))
    page.wait_for_selector(".o_screen_remark_panel")
    assert send(page)["covers_label"] == "Stone code, Department"


def test_several_things_from_the_last_corner_to_the_first(signed_in):
    page = signed_in()
    open_lot(page)
    turn_on(page)
    weight = box(page, ".o_field_widget[name=weight]")
    split = box(page, "button[name=action_split]")
    top = min(weight["y"], split["y"]) - 4
    left = min(weight["x"], split["x"]) - 4
    right = max(weight["x"] + weight["width"], split["x"] + split["width"]) + 4
    bottom = max(weight["y"] + weight["height"], split["y"] + split["height"]) + 4
    drag(page, (right, bottom), (left, top))
    page.wait_for_selector(".o_screen_remark_panel")
    kept = send(page)
    assert {"field:weight", "button:action_split"} <= set(kept["covers"].split(","))
    assert kept["at_x"] < kept["to_x"] and kept["at_y"] < kept["to_y"]


def test_a_press_that_barely_moves_is_a_click(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    x, y = centre(page, ".o_probe_weigh")
    drag(page, (x, y), (x + 3, y + 2))
    page.wait_for_selector(".o_screen_remark_panel")
    assert page.inner_text(".o_screen_remark_sentence") == "The button Weigh, on Workshop"
    assert page.inner_text(".o_probe_weighed") == "0"


def test_an_area_stays_in_its_window(signed_in):
    page = signed_in()
    open_workshop(page)
    page.click(".o_probe_open_prices")
    page.wait_for_selector(".o_probe_margin")
    turn_on(page)
    b = box(page, ".o_probe_margin")
    drag(page, (b["x"] - 4, b["y"] - 4), (1390, 890))  # let go far outside the window
    page.wait_for_selector(".o_screen_remark_panel")
    kept = send(page)
    assert kept["dialog"] == "Product Prices."
    assert "Margin" in kept["covers_label"]
    assert kept["to_x"] <= 1 and kept["to_y"] <= 1


def test_escape_gives_up_the_area(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    start, end = around(page, ".o_probe_take")
    page.mouse.move(*start)
    page.mouse.down()
    page.mouse.move(*end, steps=5)
    assert page.is_visible(".o_screen_remark_area")
    page.keyboard.press("Escape")
    page.mouse.up()
    page.wait_for_timeout(300)
    assert not page.is_visible(".o_screen_remark_area")
    assert page.locator(".o_screen_remark_panel").count() == 0
    assert page.locator(".o_screen_remark_band").count() == 1


def test_go_there_draws_the_area_again(signed_in):
    page = signed_in()
    open_workshop(page)
    turn_on(page)
    start, end = around(page, ".o_probe_take")
    drag(page, start, end)
    page.wait_for_selector(".o_screen_remark_panel")
    send(page)
    page.click(".o_screen_remark_mine_toggle")
    page.locator(".o_screen_remark_mine_item button").first.click()
    page.wait_for_selector(".o_screen_remark_spot", state="visible")
    shown = box(page, ".o_screen_remark_spot")  # 3 pixels around the area
    for got, drawn in ((shown["x"] + 3, start[0]), (shown["y"] + 3, start[1])):
        assert abs(got - drawn) <= 3
    assert abs(shown["x"] + shown["width"] - 3 - end[0]) <= 3
    assert page.locator(".o_screen_remark_dot").count() == 0


def test_a_field_that_holds_the_cursor_keeps_it(signed_in):
    page = signed_in()
    open_workshop(page)
    # a list shown while its field holds the cursor, as a suite's lists to type in
    page.evaluate(
        """() => {
            const input = document.querySelector(".o_probe_code");
            input.insertAdjacentHTML("afterend", '<ul class="o_probe_list"><li class="o_probe_option">Ruby</li></ul>');
            const list = input.nextElementSibling;
            list.hidden = true;
            input.addEventListener("focus", () => (list.hidden = false));
            input.addEventListener("blur", () => (list.hidden = true));
        }"""
    )
    page.click(".o_probe_code")
    value = page.input_value(".o_probe_code")
    turn_on(page)
    assert page.is_visible(".o_probe_option")
    page.keyboard.type("xyz")  # not written into the page
    x, y = centre(page, ".o_probe_option")
    page.mouse.click(x, y)
    page.wait_for_selector(".o_screen_remark_panel")
    assert page.is_visible(".o_probe_option")
    assert page.input_value(".o_probe_code") == value
    page.fill(".o_screen_remark_panel textarea", "Rubies are missing")
    assert page.input_value(".o_screen_remark_panel textarea") == "Rubies are missing"
