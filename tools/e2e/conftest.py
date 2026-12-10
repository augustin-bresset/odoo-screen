"""A browser on the throwaway Odoo of tools/compose.test.yml, and people to sign in as."""

from __future__ import annotations

import functools
import json
import os
import urllib.request
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, sync_playwright

URL = os.environ.get("ODOO_URL", "http://127.0.0.1:8095")
DB = "odoo_screen_test"
# "Add a line", under the list of a form: a link in Odoo 18, a button from Odoo 19.
ADD_A_LINE = ".o_field_x2many_list_row_add a, .o_field_x2many_list_row_add button"
# The windows a screen may open above the navbar: Odoo's dialogs, and those the probe draws itself.
WINDOWS = ".o_dialog, .o_probe_prices, .o_probe_models"
PEOPLE = {
    "worker": ("Wan Worker", ["base.group_user"]),
    "reader": ("Kim Reader", ["base.group_user", "screen_remark.group_remark_reader"]),
    "keeper": ("Kit Keeper", ["base.group_user", "screen_info.group_info_technical"]),
}


def rpc(service: str, method: str, *args: Any) -> Any:
    body = json.dumps(
        {"jsonrpc": "2.0", "method": "call", "params": {"service": service, "method": method, "args": args}}
    )
    request = urllib.request.Request(f"{URL}/jsonrpc", body.encode(), {"Content-Type": "application/json"})
    answer = json.loads(urllib.request.urlopen(request, timeout=60).read())
    if "error" in answer:
        raise RuntimeError(answer["error"]["data"]["message"])
    return answer["result"]


def admin(model: str, method: str, *args: Any, **kwargs: Any) -> Any:
    uid = rpc("common", "login", DB, "admin", "admin")
    return rpc("object", "execute_kw", DB, uid, "admin", model, method, list(args), kwargs)


def ref(xmlid: str) -> int:
    module, name = xmlid.split(".")
    return admin("ir.model.data", "check_object_reference", module, name)[1]


@functools.cache
def groups_field() -> str:
    """The groups of a user: `groups_id` up to Odoo 18, `group_ids` from Odoo 19.

    The one this Odoo has is asked, so that the tests run on every version.
    """
    return "group_ids" if "group_ids" in admin("res.users", "fields_get", ["group_ids"]) else "groups_id"


def groups(*xmlids: str) -> dict[str, list[tuple[int, int, list[int]]]]:
    """For `create` or `write` on `res.users`: exactly these groups."""
    return {groups_field(): [(6, 0, [ref(xmlid) for xmlid in xmlids])]}


def add_group(xmlid: str) -> dict[str, list[tuple[int, int]]]:
    """For `write` on `res.users`: this group, besides those the user has."""
    return {groups_field(): [(4, ref(xmlid))]}


@pytest.fixture(scope="session", autouse=True)
def people() -> None:
    # The tests read every remark as admin: admin is given the role, as nobody has it by default.
    admin("res.users", "write", [2], add_group("screen_remark.group_remark_reader"))
    for login, (name, xmlids) in PEOPLE.items():
        if not admin("res.users", "search", [("login", "=", login)]):
            admin("res.users", "create", {"login": login, "name": name, "password": login, **groups(*xmlids)})


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as p:
        launched = p.chromium.launch()
        yield launched
        launched.close()


@pytest.fixture
def signed_in(browser: Browser) -> Iterator[Callable[..., Page]]:
    contexts = []

    def sign_in(login: str = "worker", touch: bool = False, width: int = 1400) -> Page:
        context = browser.new_context(
            viewport={"width": width, "height": 900}, has_touch=touch, is_mobile=touch and width < 600
        )
        contexts.append(context)
        page = context.new_page()
        page.goto(f"{URL}/web/login")
        page.fill("input[name=login]", login)
        page.fill("input[name=password]", login)
        page.click("button[type=submit]")
        page.wait_for_selector(".o_main_navbar, .o_action_manager", timeout=60000)
        return page

    yield sign_in
    for context in contexts:
        context.close()


def lot_id() -> int:
    return ref("remark_probe.probe_lot_one")


def open_lot(page: Page) -> None:
    page.goto(f"{URL}/odoo/action-remark_probe.action_probe/{lot_id()}")
    page.wait_for_selector(".o_form_view .o_field_widget[name=weight]")


def open_screen(page: Page, path: str, ready: str) -> None:
    page.goto(f"{URL}/odoo/{path}")
    page.wait_for_selector(ready)


def zone_at(page: Page, selector: str, within: bool = False) -> dict[str, Any] | None:
    """What zoneAt finds at the centre of the first element matching `selector`.

    With `within`, also what is around it, outermost first: `[kind, name, label]` each.
    """
    box = page.locator(selector).first.bounding_box()
    assert box, f"{selector} is not on the screen"
    return page.evaluate(
        """([x, y, within]) => {
            const z = odoo.loader.modules.get("@screen_point/zone").zoneAt(x, y);
            if (!z) {
                return null;
            }
            const found = { element: z.element, name: z.name, label: z.label };
            if (within) {
                found.within = z.within.map((around) => [around.kind, around.name, around.label]);
            }
            return found;
        }""",
        [box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, within],
    )


def labels_of(page: Page, scope: str) -> list[str]:
    """Every label zoneAt gives on the elements of `scope`: the things' own, and those of what is around them."""
    return page.evaluate(
        """(scope) => {
            const { zoneAt } = odoo.loader.modules.get("@screen_point/zone");
            const found = new Set();
            for (const el of document.querySelectorAll(scope)) {
                const r = el.getBoundingClientRect();
                if (!r.width || !r.height) continue;
                // the centre, and near the top left corner, where the words of a wide box are
                const points = [
                    [r.left + r.width / 2, r.top + r.height / 2],
                    [r.left + Math.min(r.width / 2, 12), r.top + Math.min(r.height / 2, 10)],
                ];
                for (const [x, y] of points) {
                    const z = zoneAt(x, y);
                    if (!z) continue;
                    if (z.label) found.add(z.label);
                    for (const around of z.within) {
                        if (around.label) found.add(around.label);
                    }
                }
            }
            return [...found];
        }""",
        scope,
    )


def outline_of(page: Page) -> dict[str, float]:
    """The rectangle of the outline, without its margin of 3 pixels."""
    return page.evaluate(
        """() => {
            const r = document.querySelector(".o_screen_remark_outline").getBoundingClientRect();
            return { left: r.left + 3, top: r.top + 3, right: r.right - 3, bottom: r.bottom - 3 };
        }"""
    )


def hover(page: Page, selector: str) -> None:
    """With the mode on: the mouse over the centre of `selector`, and the time of a frame."""
    x, y = centre(page, selector)
    page.mouse.move(x, y)
    page.wait_for_timeout(200)


def remarks_of(login: str) -> list[dict[str, Any]]:
    uid = admin("res.users", "search", [("login", "=", login)])[0]
    return admin("screen.remark", "search_read", [("author_id", "=", uid)], order="id desc")


def centre(page: Page, selector: str) -> tuple[float, float]:
    box = page.locator(selector).first.bounding_box()
    assert box, f"{selector} is not on the screen"
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def turn_on(page: Page) -> None:
    """The systray button; while a window covers it, the button the module floats above the page."""
    if page.locator(WINDOWS).count():
        page.click(".o_screen_remark_float")
    else:
        page.click(".o_screen_remark_toggle")
    page.wait_for_selector(".o_screen_remark_band")


def point(page: Page, selector: str) -> None:
    """With the mode on: the mouse over `selector`, then a click on it; the panel opens."""
    x, y = centre(page, selector)
    page.mouse.move(x, y)
    page.wait_for_timeout(100)
    page.mouse.click(x, y)
    page.wait_for_selector(".o_screen_remark_panel")


def remark(page: Page, selector: str, text: str = "", blocking: bool = False) -> None:
    turn_on(page)
    point(page, selector)
    if text:
        page.fill(".o_screen_remark_panel textarea", text)
    if blocking:
        page.check(".o_screen_remark_blocking input")
    page.click(".o_screen_remark_send")
    page.wait_for_selector(".o_screen_remark_sent")
