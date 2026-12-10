"""The mode, the panel and My remarks speak the person's language: nothing English is left."""

import re

import pytest
from conftest import admin, groups, hover, open_lot, point, turn_on

PEOPLE = {"thai": ("th_TH", "Somsri Thai"), "french": ("fr_FR", "Fanny French")}


@pytest.fixture(scope="module", autouse=True)
def languages():
    codes = [code for code, _ in PEOPLE.values()]
    ids = admin("res.lang", "search", [("code", "in", codes), ("active", "in", [True, False])])
    wizard = admin("base.language.install", "create", {"lang_ids": [(6, 0, ids)], "overwrite": True})
    admin("base.language.install", "lang_install", [wizard])
    for login, (code, name) in PEOPLE.items():
        if not admin("res.users", "search", [("login", "=", login)]):
            admin(
                "res.users",
                "create",
                {
                    "login": login,
                    "name": name,
                    "password": login,
                    "lang": code,
                    **groups("base.group_user"),
                },
            )


def english_left(text):
    """Words of the module's English that should not be there any more."""
    words = ["Point at", "Stop", "Send", "Cancel", "Click", "field", "It stops me", "Say it", "My remarks", "Remark"]
    return [w for w in words if re.search(rf"\b{re.escape(w)}\b", text)]


@pytest.mark.parametrize("login", ["thai", "french"])
def test_nothing_english_is_left(signed_in, login):
    page = signed_in(login)
    open_lot(page)
    bar = page.inner_text(".o_screen_remark_systray")
    turn_on(page)
    band = page.inner_text(".o_screen_remark_band")
    hover(page, ".o_breadcrumb .o_last_breadcrumb_item")
    part = page.inner_text(".o_screen_remark_tag")  # a part of the screen, in the module's own words
    point(page, ".o_field_widget[name=weight] input")
    tag = page.inner_text(".o_screen_remark_tag")
    panel = page.inner_text(".o_screen_remark_panel") + page.get_attribute(
        ".o_screen_remark_panel textarea", "placeholder"
    )
    page.keyboard.press("Escape")
    page.keyboard.press("Escape")
    page.click(".o_screen_remark_mine_toggle")
    page.wait_for_selector(".o_screen_remark_mine_body p, .o_screen_remark_mine_item")
    page.wait_for_timeout(300)
    mine = page.inner_text(".o_screen_remark_mine_body")
    # "Weight", "Measures" and "Lots" are the probe's own words, untranslated: they are not the module's
    seen = " ".join([bar, band, part, tag, panel, mine])
    for word in ("Weight", "Measures", "Lots"):
        seen = seen.replace(word, "")
    assert english_left(seen) == [], seen
    assert ", on " not in seen and ", in " not in seen and "The " not in seen, seen
    if login == "thai":
        assert "ชี้ไปที่สิ่งที่ทำให้คุณติดขัด" in band
        assert "เส้นทางด้านบน" in part
        assert panel.startswith("ช่อง Weight ในส่วน Measures ใน Lots")
    else:
        assert "Pointez ce qui vous gêne" in band
        assert "Le chemin en haut" in part
        assert panel.startswith("Le champ Weight, dans Measures, sur Lots")
