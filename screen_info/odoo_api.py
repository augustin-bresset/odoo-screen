"""The internals of Odoo this module reads, each in one place: here.

Written for Odoo 20. What moves from one version of Odoo to the next is
changed here, and nowhere else; the tests say whether the rules written
below still hold.

Two kinds of reads, kept apart:

- as the person (`env` as it comes): whether they may read a model, what
  `fields_get` tells them of a field, the view Odoo gives them, the menus
  they see. What Odoo hides from them is not found here either;
- as the system (`sudo()`), only for what a module says of itself and never
  for a record of the company: the modules of a field (`ir.model.fields`,
  `ir.model.data`), the name, summary, author and website of a module
  (`ir.module.module`), the name of a model (`ir.model`), the name, the
  help and the views of a window (`ir.actions`), and the pages the settings
  point to (the views of `res.config.settings`).
"""

import json
import re
from collections import Counter
from urllib.parse import quote

from lxml import etree, html
from odoo import release
from odoo.http import request
from odoo.tools import file_open

DOCUMENTATION = "https://www.odoo.com/documentation"
# The languages the documentation is published in: its folders on the site, read on a page of it.
DOC_LANGUAGES = frozenset(
    [
        "ar",
        "de",
        "es",
        "fr",
        "id",
        "it",
        "ja",
        "ko",
        "nl",
        "pl",
        "pt_BR",
        "ro",
        "sl",
        "sv",
        "th",
        "vi",
        "zh_CN",
        "zh_TW",
    ]
)
# A page of the documentation, as a setting names it: a path from its root, with or without a heading.
DOC_PATH = re.compile(r"/[A-Za-z0-9_\-]+(/[A-Za-z0-9_\-]+)*\.html(#[A-Za-z0-9_\-.]+)?")
MAX_DOC_PATH = 200
MAX_HELP = 1200  # characters of the description of a window
MAX_CHOICES = 12  # values of a selection said one by one

# What `fields_get` is asked: nothing that depends on a record.
FIELD_FACTS = ["string", "help", "type", "required", "readonly", "store", "related", "selection", "relation"]
# What ends a line, in the description of a window.
BLOCKS = frozenset(["p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "table"])


# --- The person -----------------------------------------------------------------


def internal(user):
    """Whether the person works in the back office: not a portal user, not the public one."""
    return bool(user) and user._is_internal()


def in_debug():
    """Whether the page of the person is in developer mode; false where there is no page (a test, a cron)."""
    return bool(request and request.session.debug)


def has_group(user, xmlid):
    return user.has_group(xmlid)


def readable(env, model):
    """Whether `model` is a model of this database that the person may read."""
    if not model or model not in env:
        return False
    Model = env[model]
    return not Model._abstract and Model.has_access("read")


# --- A field ----------------------------------------------------------------------


def field_of(env, model, path):
    """What the person may know of the field at the end of `path` (`line_ids.amount`), read as them.

    `(model, name, facts)`: the model that holds the field, its name there, and
    what `fields_get` says of it. None when a step of the path is not a field
    the person may see, on a model they may read, or is not a relation before
    the last: a field hidden from them is, for them, not there.
    """
    names = path.split(".")
    facts = None
    for i, name in enumerate(names):
        if not readable(env, model):
            return None
        facts = env[model].fields_get([name], FIELD_FACTS).get(name)
        if not facts:
            return None
        if i < len(names) - 1:
            model = facts.get("relation")
            if not model:
                return None
    return model, names[-1], facts


def field_computed(env, model, name):
    """Whether Odoo works the value of a field out by itself, and it is not a copy of another field."""
    field = env[model]._fields.get(name)
    return bool(field and field.compute and not field.related)


def field_related(env, model, name):
    """The path a field copies its value from (`partner_id.email`), or None."""
    field = env[model]._fields.get(name)
    related = field.related if field else None
    if not related:
        return None
    return related if isinstance(related, str) else ".".join(related)


def field_modules(env, model, name):
    """The installed modules that declare a field, by technical name: the one that made it first.

    `ir.model.fields` says which modules, the field itself in which order they
    were loaded.
    """
    declared = env["ir.model.fields"]._get(model, name).modules or ""
    names = [module.strip() for module in declared.split(",") if module.strip()]
    field = env[model]._fields.get(name)
    order = list(getattr(field, "_modules", ()) or ())
    return sorted(names, key=lambda module: order.index(module) if module in order else len(order))


def model_name(env, model):
    """The name of a model in the language of the person, as Odoo says it; None for a model not installed."""
    if not model or model not in env:
        return None
    return env["ir.model"].sudo()._get(model).name or None


def model_modules(env, model):
    """The installed modules that declare a model, by technical name."""
    declared = env["ir.model"].sudo()._get(model).modules or ""
    return [module.strip() for module in declared.split(",") if module.strip()]


# --- A view, as the person gets it ------------------------------------------------


def view_arch(env, model, view_type, view_id=None):
    """The view Odoo gives the person for a model, as a tree; None when there is none of that type.

    Odoo takes out of it what the groups of the person do not let them see.
    """
    try:
        return etree.fromstring(env[model].get_view(view_id, view_type)["arch"])
    except Exception:  # no view of that type, a view that does not build: nothing is said of it
        return None


def _named(node, tag, name):
    return [found for found in node.iter(tag) if found.get("name") == name]


def button_in(arch, name):
    """What a view says of the button of this name: `{string, help, title, type}`, each when written; or None."""
    for button in _named(arch, "button", name):
        said = {key: button.get(key) for key in ("string", "help", "title", "type") if button.get(key)}
        if said:
            return said
    return {} if _named(arch, "button", name) else None


def _always(value):
    """What a view says of `required` or `readonly`: "always", "sometimes" (it depends on the record), or None."""
    if value is None or value.strip() in ("0", "False", "false", ""):
        return None
    return "always" if value.strip() in ("1", "True", "true") else "sometimes"


def field_in(arch, path):
    """What a view adds about the field at the end of `path`: `{required, readonly}`, each "always" or "sometimes".

    The steps of the path before the last are the lists of the form the field
    is in: it is looked for inside them. Empty when the view says nothing more.
    """
    node = arch
    names = path.split(".")
    for name in names[:-1]:
        inside = _fields_of(node, name)
        if not inside:
            return {}
        node = inside[0]
    said = {}
    for field in _fields_of(node, names[-1]):
        for key in ("required", "readonly"):
            value = _always(field.get(key))
            if value and key not in said:
                said[key] = value
    return said


def _fields_of(node, name):
    """The fields of this name written in `node` itself: not those of a list drawn inside one of its fields."""
    found = []
    for field in _named(node, "field", name):
        parent = field.getparent()
        while parent is not None and parent is not node and parent.tag != "field":
            parent = parent.getparent()
        if parent is node or parent is None:
            found.append(field)
    return found


def method_module(env, model, name):
    """The module that first wrote a method of a model, by technical name; None when it is not one of a module."""
    for cls in reversed(type(env[model]).mro()):
        if name in vars(cls) and callable(vars(cls)[name]):
            return getattr(cls, "_module", None) or None
    return None


# --- A window, a menu -------------------------------------------------------------


def action_of(env, screen):
    """The action a screen names: by external identifier, by `action-<number>`, or by the tag of a client action.

    Read as the system: a person may not read the actions, and opens them all day.
    """
    Actions = env["ir.actions.actions"].sudo()
    number = re.fullmatch(r"action-(\d+)", screen)
    if number:
        found = Actions.browse(int(number.group(1))).exists()
        return env[found.type].sudo().browse(found.id) if found and found.type in env else None
    if "." in screen:
        try:
            model, res_id = env["ir.model.data"].sudo()._xmlid_to_res_model_res_id(screen, raise_if_not_found=False)
        except ValueError:
            model, res_id = None, None
        if model and res_id and model.startswith("ir.actions.") and model in env:
            found = env[model].sudo().browse(res_id).exists()
            if found:
                return found
    return env["ir.actions.client"].sudo().search([("tag", "=", screen)], limit=1) or None


def action_by_id(env, number):
    """The action of this number, as a button of a view names it; None when there is none."""
    return action_of(env, f"action-{int(number)}")


def action_open_to(env, action):
    """Whether the person may be shown a window: its groups, and its model for a window of records."""
    groups = getattr(action, "group_ids", None)
    if groups and not (groups & env.user.all_group_ids):
        return False
    return action._name != "ir.actions.act_window" or readable(env, action.res_model)


def action_view_id(action, view_type):
    """The view a window of records shows for a type of view, when it names one."""
    if action._name != "ir.actions.act_window":
        return None
    return next((view_id for view_id, mode in action.views or [] if mode == view_type and view_id), None)


def help_text(markup):
    """The description of a window as plain lines: its markup is written by a module, its words are kept."""
    if not markup or not str(markup).strip():
        return None
    try:
        root = html.fragment_fromstring(str(markup), create_parent="div")
    except (etree.ParserError, ValueError):
        return None
    text = "".join(_in_order(root))
    lines = [re.sub(r"[ \t\r\f\v\xa0]+", " ", line).strip() for line in text.split("\n")]
    said = "\n".join(line for line in lines if line)
    return said[:MAX_HELP] or None


def _in_order(node):
    """The words of a tree in the order they are read, a line break around what is drawn as a block."""
    if not isinstance(node.tag, str):
        yield node.tail or ""
        return
    block = "\n" if node.tag in BLOCKS else ""
    yield block
    if node.tag not in ("script", "style"):
        yield node.text or ""
        for child in node:
            yield from _in_order(child)
    yield block
    yield node.tail or ""


def menu_of(env, xmlid):
    """The menu of this external identifier, when the person sees it; None otherwise."""
    try:
        model, res_id = env["ir.model.data"].sudo()._xmlid_to_res_model_res_id(xmlid, raise_if_not_found=False)
    except ValueError:
        return None
    if model != "ir.ui.menu" or not res_id:
        return None
    return env["ir.ui.menu"].browse(res_id).exists()._filter_visible_menus() or None


def menu_action(menu):
    """The action a menu opens, read as the system; None for a menu that only holds others."""
    action = menu.sudo().action
    return action or None


def menu_names(menu):
    """The names of a menu and of those that hold it, outermost first, in the language of the person."""
    names = []
    while menu and len(names) < 8:
        names.insert(0, menu.name or "")
        menu = menu.parent_id
    return [name for name in names if name]


def menus_to(env, action, app=None):
    """The menu the person sees that opens an action: the one of the app they are in, when one is; else None."""
    menus = env["ir.ui.menu"].search([("action", "=", f"{action._name},{action.id}")])._filter_visible_menus()
    if not menus:
        return None
    if app:
        root = menu_of(env, app)
        inside = menus.filtered(lambda menu: root and menu.parent_path.startswith(f"{root.id}/"))
        menus = inside or menus
    return menus[0]


def xmlid_module(record):
    """The module that made a record of Odoo (an action, a menu), by technical name; None for one made by hand."""
    xmlid = record.sudo().get_external_id().get(record.id)
    return xmlid.partition(".")[0] if xmlid else None


def xmlid_of(record):
    return record.sudo().get_external_id().get(record.id) or None


# --- The modules ------------------------------------------------------------------


def _site(address):
    """The website of a module, when it is one a link may lead to."""
    address = (address or "").strip()
    return address if re.fullmatch(r"https?://[^\s<>\"']{3,200}", address) else None


def modules_said(env, names):
    """What each installed module says of itself, in the order given: its name as people read it, its
    summary, its author, and its website when the author is not Odoo."""
    modules = env["ir.module.module"].sudo().search([("name", "in", list(names)), ("state", "=", "installed")])
    by_name = {module.name: module for module in modules}
    said = []
    for name in names:
        module = by_name.get(name)
        if not module:
            continue
        author = (module.author or "").strip()
        by_odoo = bool(re.search(r"\b(odoo|openerp)\b", author, re.IGNORECASE))
        said.append(
            {
                "name": name,
                "title": module.shortdesc or name,
                "summary": module.summary or None,
                "author": author or None,
                "website": None if by_odoo else _site(module.website),
            }
        )
    return said


# --- The documentation ------------------------------------------------------------


def doc_version():
    """The version of the documentation, as the web client of Odoo says it: `20.0`, or `master` before a release."""
    info = release.version_info
    return f"{info[0]}.{info[1]}".replace("~", "-") if "final" in info else "master"


def doc_language(lang):
    """The folder of the documentation in the language of the person; None where it is read in English."""
    lang = lang or ""
    if lang in DOC_LANGUAGES:
        return lang
    short = lang.partition("_")[0]
    return short if short in DOC_LANGUAGES else None


def doc_base(lang, version=None):
    """Where the documentation starts for a language: the address every page is added to."""
    folder = doc_language(lang)
    return f"{DOCUMENTATION}/{version or doc_version()}" + (f"/{folder}" if folder else "")


def doc_search(base, words):
    """The search of the documentation for some words."""
    return f"{base}/search.html?q={quote(words, safe='')}"


def doc_path(value):
    """A page of the documentation as a setting names it, when it is a path inside it; None otherwise."""
    value = (value or "").strip()
    if len(value) > MAX_DOC_PATH or ".." in value or not DOC_PATH.fullmatch(value):
        return None
    return value


def documented_settings(env):
    """The pages the settings point to, as their views say: `(module, path, label, fields)` each.

    Every view of the settings is read by itself, so that a page is the one of
    the module that wrote it: `module` is the view's. `label` is what the
    setting is called (its `string`, else the label of its first field);
    `fields`, the names of the fields inside it.
    """
    views = env["ir.ui.view"].sudo().search([("model", "=", "res.config.settings")])
    owners = views.get_external_id()
    strings = {}
    found = []
    for view in views:
        module = (owners.get(view.id) or "").partition(".")[0]
        if not module:
            continue
        try:
            arch = etree.fromstring(view.arch or "<data/>")
        except etree.XMLSyntaxError:
            continue
        for setting in arch.iter("setting"):
            path = doc_path(setting.get("documentation"))
            if not path:
                continue
            fields = tuple(field.get("name") for field in setting.iter("field") if field.get("name"))
            label = setting.get("string")
            if not label and fields:
                if not strings:
                    strings.update(env["res.config.settings"].sudo().fields_get(None, ["string"]))
                label = strings.get(fields[0], {}).get("string")
            found.append((module, path, label or None, fields))
    return tuple(found)


def doc_root_of(paths):
    """Where most of the pages of a module are: `/applications/sales/crm`, else `/applications/sales`; or None."""
    folders = [path.partition("#")[0].rsplit(".html", 1)[0].split("/")[1:] for path in paths]
    for depth in (3, 2):
        counted = Counter("/" + "/".join(parts[:depth]) for parts in folders if len(parts) >= depth)
        if counted:
            root, times = counted.most_common(1)[0]
            if times * 2 > len(folders):
                return root
    return None


def doc_roots():
    """Where the documentation of each module starts, as `tools/docs_index.py` wrote it: `{module: path}`."""
    try:
        with file_open("screen_info/data/doc_roots.json") as kept:
            roots = json.load(kept)
    except (OSError, ValueError):
        return {}
    return {module: path for module, path in roots.items() if isinstance(path, str) and doc_path(f"{path}.html")}
