"""screen_use: the page counts its gestures and which follows which, and hands them over."""

import pytest
from conftest import URL, add_group, admin, lot_id, open_lot

COUNTER = """([settings, steps]) => {
    const { makeCounter } = odoo.loader.modules.get("@screen_use/use_service");
    let now = 0;
    const counter = makeCounter(settings, () => now);
    for (const [minutes, what, ...args] of steps) {
        now += minutes * 60 * 1000;
        counter[what](...args);
    }
    return counter.take().map((r) => [r.name, r.after ? r.after.name : null, r.count, r.refused]).sort();
}"""
SETTINGS = {"gestures": ["lot.scan", "lot.weigh"], "pause": 30}


@pytest.fixture(scope="module", autouse=True)
def reader():
    """The tests read the counts as admin: admin is given the group, as nobody has it by default."""
    admin("res.users", "write", [2], add_group("screen_use.group_use_reader"))


def scan(name="scan"):
    return {"kind": "method", "model": "lot", "name": name}


def counted(page, steps):
    return page.evaluate(COUNTER, [SETTINGS, steps])


def enable(value):
    ids = admin("ir.config_parameter", "search", [("key", "=", "screen_use.enabled")])
    admin("ir.config_parameter", "write", ids, {"value": str(value)})


def leave(page):
    """The page is told it leaves, and hands its counts over; then it leaves for another.

    The event is sent by hand: a headless browser does not always send the last request of a page it
    navigates away from, and that is the browser's, not what is tested here.
    """
    page.evaluate("window.dispatchEvent(new Event('pagehide'))")
    page.wait_for_timeout(500)
    page.goto(f"{URL}/web/login")
    page.wait_for_timeout(1000)


def rows():
    counts = admin("screen.use.count", "search_read", [], ["gesture_id", "after_id", "count", "refused"])
    gestures = {g["id"]: g for g in admin("screen.use.gesture", "search_read", [], ["kind", "window", "name"])}
    return [
        (gestures[c["gesture_id"][0]], gestures[c["after_id"][0]] if c["after_id"] else None, c["count"])
        for c in counts
    ]


def test_two_gestures_in_a_row_are_a_pair(signed_in):
    page = signed_in()
    found = counted(
        page,
        [
            [0, "asked", 1, scan()],
            [0, "answered", 1, "done"],
            [1, "asked", 2, scan("weigh")],
            [0, "answered", 2, "done"],
            [1, "asked", 3, scan()],
            [0, "answered", 3, "refused"],
        ],
    )
    assert found == [["scan", None, 1, 0], ["scan", "weigh", 0, 1], ["weigh", "scan", 1, 0]]


def test_a_pair_is_not_counted_across_a_pause(signed_in):
    page = signed_in()
    steps = [[0, "asked", 1, scan()], [0, "answered", 1, "done"], [31, "asked", 2, scan("weigh")]]
    assert counted(page, [*steps, [0, "answered", 2, "done"]]) == [["scan", None, 1, 0], ["weigh", None, 1, 0]]


def test_what_is_not_declared_or_says_nothing_is_not_counted(signed_in):
    page = signed_in()
    found = counted(
        page,
        [
            [0, "asked", 1, scan("search_read")],  # not declared
            [0, "answered", 1, "done"],
            [0, "asked", 2, scan()],
            [0, "answered", 2, None],  # a fault, a connection lost
            [0, "asked", 3, {"kind": "button", "model": "lot", "name": "action_confirm"}],
            [0, "answered", 3, "done"],
            [0, "opened", "lot.action_lots"],
        ],
    )
    # the button follows the scan that was asked, though its answer said nothing
    assert found == [["action_confirm", "scan", 1, 0], ["lot.action_lots", "action_confirm", 1, 0]]


def test_two_tabs_are_two_threads(signed_in):
    page = signed_in()
    one = counted(page, [[0, "asked", 1, scan()], [0, "answered", 1, "done"]])
    other = counted(page, [[0, "asked", 1, scan("weigh")], [0, "answered", 1, "done"]])
    assert (one, other) == ([["scan", None, 1, 0]], [["weigh", None, 1, 0]])


def test_nothing_is_counted_when_it_is_off(signed_in):
    enable(False)
    before = len(rows())
    page = signed_in()
    open_lot(page)
    leave(page)
    assert len(rows()) == before


def test_the_page_hands_over_what_was_done_on_a_real_screen(signed_in):
    enable(True)
    try:
        admin("remark.probe", "write", [lot_id()], {"state": "draft"})
        page = signed_in()
        said = []  # what the page asked of the module and what failed, shown if the counts do not come
        page.on("response", lambda r: said.append((r.status, r.url)) if "screen_use" in r.url else None)
        page.on("requestfailed", lambda r: said.append(("failed", r.url, r.failure)))
        page.on("console", lambda m: said.append(("console", m.text)) if m.type == "error" else None)
        open_lot(page)
        page.click("button[name=action_confirm]")
        page.wait_for_timeout(800)
        leave(page)
        found = rows()
        for _ in range(20):  # the counts are handed over while the page leaves: they come a moment later
            if any(gesture["name"] == "action_confirm" for gesture, _, _ in found):
                break
            page.wait_for_timeout(500)
            found = rows()
    finally:
        enable(False)
        admin("remark.probe", "write", [lot_id()], {"state": "draft"})
    by_name = {gesture["name"]: (gesture, after) for gesture, after, _ in found}
    assert {"web_read", "action_confirm", "remark_probe.action_probe"} <= set(by_name), (found, said)
    read, _ = by_name["web_read"]
    assert (read["kind"], read["window"]) == ("method", "remark_probe.action_probe/lot")
    opened, _ = by_name["remark_probe.action_probe"]
    assert opened["kind"] == "action"
    button, after = by_name["action_confirm"]
    assert (button["kind"], button["window"]) == ("button", "remark.probe")
    assert after is not None  # it followed something done on this page
    assert not any(name in by_name for name in ("search_read", "web_search_read", "has_group"))


def test_the_counts_are_read_in_a_table(signed_in):
    admin("res.users", "write", [2], {"password": "admin"})
    page = signed_in("admin")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"{URL}/odoo/action-screen_use.action_screen_use_report")
    page.wait_for_selector(".o_pivot, .o_view_nocontent")
    page.click(".o_switch_view.o_list")
    page.wait_for_selector(".o_list_view, .o_view_nocontent")
    assert not errors
