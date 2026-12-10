#!/usr/bin/env python3
"""The index of the documentation of Odoo that screen_info ships: titles and addresses, never a text.

    tools/docs_index.py                    Odoo 20.0, English and French
    tools/docs_index.py --version 21.0 --languages en fr th

The documentation is built with Sphinx, which publishes beside it the list of
its pages and of their headings: `objects.inv`, one per language. This reads
it and writes, into `screen_info/static/docs/`, one file per language:

    {"version": "20.0", "lang": "fr",
     "pages": {"applications/sales/crm": ["CRM", [["anchor", "Title"], ...]], ...}}

and, into `screen_info/data/doc_roots.json`, where the documentation of each
module starts (`{"crm": "/applications/sales/crm"}`): the pages of the
applications, by the names below, kept only when the page is there.

Only the pages of the applications: what is written for those who develop,
contribute or host is not what a person asks about a field. Nothing is needed
but Python.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
import zlib
from pathlib import Path

SITE = "https://www.odoo.com/documentation"
HERE = Path(__file__).resolve().parent
MODULE = HERE.parent / "screen_info"
KEPT = "applications/"  # the part of the documentation that is indexed
MAX_TITLE = 70  # a longer heading is a sentence: no label of a screen matches it
MAX_SIZE = 250 * 1024  # bytes of one file: past it, the headings of the longest pages are dropped
# A heading the documentation gave no title: Sphinx then says its name (`activities/important`).
UNTITLED = re.compile(r"[a-z0-9]+([/_-][a-z0-9]+)+")

# name role priority address title: the title may hold spaces, and so may the name.
LINE = re.compile(r"(.+?)\s+(\S+)\s+(-?\d+)\s+?(\S*)\s+(.*)")

# The module whose documentation is the page of that name, where the two differ. A module that
# has the name of its page (`crm`, `purchase`, `fleet`) needs no line. Checked against the
# inventory: a line whose page is gone is left out of what is written.
MODULE_PAGES = {
    "account": "applications/finance/accounting",
    "account_accountant": "applications/finance/accounting",
    "appointment": "applications/productivity/appointments",
    "base": "applications/general",
    "base_setup": "applications/general",
    "data_cleaning": "applications/productivity/data_cleaning",
    "hr": "applications/hr/employees",
    "hr_appraisal": "applications/hr/appraisals",
    "hr_attendance": "applications/hr/attendances",
    "hr_expense": "applications/finance/expenses",
    "hr_holidays": "applications/hr/time_off",
    "hr_payroll": "applications/hr/payroll",
    "hr_recruitment": "applications/hr/recruitment",
    "hr_referral": "applications/hr/referrals",
    "hr_timesheet": "applications/services/timesheets",
    "im_livechat": "applications/websites/livechat",
    "industry_fsm": "applications/services/field_service",
    "iot": "applications/general/iot",
    "mail": "applications/productivity/discuss",
    "mass_mailing": "applications/marketing/email_marketing",
    "mass_mailing_sms": "applications/marketing/sms_marketing",
    "mrp": "applications/inventory_and_mrp/manufacturing",
    "mrp_plm": "applications/inventory_and_mrp/plm",
    "payment": "applications/finance/payment_providers",
    "product": "applications/sales/sales/products_prices",
    "project_todo": "applications/productivity/to_do",
    "repair": "applications/inventory_and_mrp/repairs",
    "sale": "applications/sales/sales",
    "sale_renting": "applications/sales/rental",
    "sale_subscription": "applications/sales/subscriptions",
    "social": "applications/marketing/social_marketing",
    "stock": "applications/inventory_and_mrp/inventory",
    "stock_barcode": "applications/inventory_and_mrp/barcode",
    "survey": "applications/marketing/surveys",
    "voip": "applications/productivity/phone",
    "web_studio": "applications/studio",
    "website_blog": "applications/websites/blog",
    "website_forum": "applications/websites/forum",
    "website_sale": "applications/websites/ecommerce",
    "website_slides": "applications/websites/elearning",
    "event": "applications/marketing/events",
}


def inventory_url(version: str, lang: str) -> str:
    """Where the inventory of a language is: English has no folder of its own."""
    folder = "" if lang == "en" else f"{lang}/"
    return f"{SITE}/{version}/{folder}objects.inv"


def decode(raw: bytes) -> list[tuple[str, str, str, str]]:
    """An inventory of Sphinx, version 2, as `(name, role, address, title)`.

    Four lines of text say what it is; what follows is compressed with zlib,
    one thing per line. An address that ends with `$` ends with the name; a
    title `-` is the name.
    """
    head, _, body = raw.partition(b"\n")
    if head.strip() != b"# Sphinx inventory version 2":
        raise ValueError(f"not an inventory of Sphinx, version 2: {head[:60]!r}")
    for _ in range(3):  # the project, its version, and the line that says the rest is compressed
        line, _, body = body.partition(b"\n")
        if not line.startswith(b"#"):
            raise ValueError(f"a line of the header is missing: {line[:60]!r}")
    things = []
    for line in zlib.decompress(body).decode("utf-8").splitlines():
        found = LINE.fullmatch(line.rstrip())
        if not found:
            continue
        name, role, _priority, address, title = found.groups()
        if address.endswith("$"):
            address = address[:-1] + name
        things.append((name, role, address, name if title == "-" else title))
    return things


def clean(title: str) -> str:
    return re.sub(r"\s+", " ", title).strip()


def pages_of(things: list[tuple[str, str, str, str]]) -> dict[str, list]:
    """The pages of the applications, each with its title and its headings: `{page: [title, [[anchor, title]]]}`."""
    pages: dict[str, list] = {}
    for _name, role, address, title in things:
        if role == "std:doc" and address.startswith(KEPT) and address.endswith(".html"):
            pages[address[: -len(".html")]] = [clean(title), []]
    for _name, role, address, title in things:
        page, _, anchor = address.partition("#")
        page = page[: -len(".html")] if page.endswith(".html") else page
        title = clean(title)
        if role != "std:label" or page not in pages or not anchor or not title or len(title) > MAX_TITLE:
            continue
        if UNTITLED.fullmatch(title):
            continue
        headings = pages[page][1]
        said = {pages[page][0].casefold(), *(heading[1].casefold() for heading in headings)}
        if title.casefold() not in said:  # a heading that says what the page says, or what another says
            headings.append([anchor, title])
    return dict(sorted(pages.items()))


def written(index: dict) -> bytes:
    return json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def trimmed(index: dict) -> dict:
    """The index under the size a file may have: the headings of the longest pages go first."""
    pages = index["pages"]
    while len(written(index)) > MAX_SIZE:
        longest = max(pages, key=lambda page: len(pages[page][1]))
        if not pages[longest][1]:
            break
        pages[longest][1] = pages[longest][1][: len(pages[longest][1]) // 2]
    return index


def roots_of(pages: dict[str, list]) -> dict[str, str]:
    """Where the documentation of each module starts: the page of its application."""
    roots = {}
    for page in pages:
        parts = page.split("/")
        if len(parts) == 3:  # applications/<family>/<application>
            roots[parts[2]] = f"/{page}"
    for module, page in MODULE_PAGES.items():
        if page in pages:
            roots[module] = f"/{page}"
    return dict(sorted(roots.items()))


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "docs-index/1.0"})
    with urllib.request.urlopen(request, timeout=120) as answer:
        return answer.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--version", default="20.0", help="the version of the documentation (20.0, master)")
    parser.add_argument("--languages", nargs="+", default=["en", "fr"], help="en, and the folders of the site")
    asked = parser.parse_args()

    out = MODULE / "static" / "docs"
    out.mkdir(parents=True, exist_ok=True)
    for lang in asked.languages:
        url = inventory_url(asked.version, lang)
        pages = pages_of(decode(fetch(url)))
        if not pages:
            print(f"{url}: no page of the applications", file=sys.stderr)
            return 1
        index = trimmed({"version": asked.version, "lang": lang, "pages": pages})
        data = written(index)
        (out / f"{lang}.json").write_bytes(data)
        headings = sum(len(page[1]) for page in index["pages"].values())
        print(f"{lang}: {len(pages)} pages, {headings} headings, {len(data) // 1024} KB")
        if lang == "en" or lang == asked.languages[0]:
            roots = roots_of(pages)
            target = MODULE / "data" / "doc_roots.json"
            target.parent.mkdir(exist_ok=True)
            target.write_text(json.dumps(roots, indent=1, sort_keys=True) + "\n", encoding="utf-8")
            print(f"{len(roots)} modules have the page of their application")
    return 0


if __name__ == "__main__":
    sys.exit(main())
