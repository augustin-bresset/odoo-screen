"""What a thing of a screen is, said from what Odoo and its modules already say of themselves.

One call, `about(place)`, with the place as `screen_point` says it (the
action, the model, the type of view, the kind of the thing and its name). It
answers a plain dictionary, each part only when there is something to say:

- `thing`: the field, the button or the menu: its label, its help, and for a
  field what it holds and whether it must be filled;
- `modules`: the modules it comes from, as each says itself;
- `screen`: the window, its description and the menu that leads to it;
- `docs`: where the documentation of Odoo starts for the person, its search,
  and the pages the settings of those modules point to;
- `technical`: the names Odoo knows all this by, for those who may read them.

Nothing is kept, and no record is read: no value is ever in the answer.
"""

import re

from odoo import api, models

from .. import odoo_api

TECHNICAL_GROUP = "screen_info.group_info_technical"
ELEMENTS = ("field", "column", "button", "tab", "menu", "zone", "screen")
VIEWS_READ = ("form", "list", "kanban")  # the views a field or a button is looked for in
MAX_LABEL = 120
MAX_SETTINGS = 40  # pages of the settings given for the modules of one thing

# What a member of a place must look like to be listened to; anything else is dropped.
MEMBERS = {
    "record_type": (128, re.compile(r"[a-z0-9_]+(\.[a-z0-9_]+)*")),
    "view": (32, re.compile(r"[a-z_]+")),
    "screen": (200, re.compile(r"[A-Za-z0-9_.\-]+")),
    "menu": (200, re.compile(r"[a-z0-9_]+\.[A-Za-z0-9_.\-]+")),
}
# The name of the thing, by its kind: a path of fields, a method or the number of an action, a menu.
FIELD_PATH = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*){0,5}")
NAMES = {
    "field": (200, FIELD_PATH),
    "column": (200, FIELD_PATH),
    "button": (128, re.compile(r"[A-Za-z][A-Za-z0-9_]*|[0-9]{1,12}")),
    "menu": MEMBERS["menu"],
}


def asked_of(place):
    """What is listened to of a place sent by a page: the members that look like what they should be."""
    if not isinstance(place, dict):
        return {}
    asked = {}
    for member, (longest, shape) in MEMBERS.items():
        value = place.get(member)
        if isinstance(value, str) and len(value) <= longest and shape.fullmatch(value):
            asked[member] = value
    element = place.get("element")
    if isinstance(element, str) and element in ELEMENTS:
        asked["element"] = element
        name = place.get("field")
        longest, shape = NAMES.get(element, (0, None))
        if shape and isinstance(name, str) and len(name) <= longest and shape.fullmatch(name):
            asked["field"] = name
    label = place.get("label")
    if isinstance(label, str) and label.strip():
        asked["label"] = re.sub(r"\s+", " ", label).strip()[:MAX_LABEL]
    if place.get("dialog"):
        asked["dialog"] = True
    return asked


def _kept(members):
    """A dictionary without what is empty."""
    return {key: value for key, value in members.items() if value not in (None, False, "", [], {})}


class ScreenInfo(models.AbstractModel):
    _name = "screen.info"
    _description = "What a thing of a screen is"

    @api.model
    def about(self, place):
        """What the thing at `place` is, for the person who asks: see the top of this file."""
        if not odoo_api.internal(self.env.user):
            return {}
        asked = asked_of(place)
        element = asked.get("element")
        model = asked.get("record_type")
        name = asked.get("field")
        view = asked.get("view") if asked.get("view") in VIEWS_READ else None

        # The window: the one shown, or for a menu the one it opens. In a dialog, the window
        # under it is not the dialog's: nothing is said of it.
        action = None
        if asked.get("screen") and not asked.get("dialog"):
            action = self._open_action(odoo_api.action_of(self.env, asked["screen"]))
        view_id = odoo_api.action_view_id(action, view) if action and view else None

        thing, modules, names = None, [], {}
        if element in ("field", "column") and model and name:
            thing, modules, names = self._field(model, name, view, view_id)
        elif element == "button" and model and name:
            thing, modules, names = self._button(model, name, view, view_id)
        elif element == "menu" and name:
            menu = odoo_api.menu_of(self.env, name)
            if menu:
                thing = {"kind": "menu", "label": menu.name, "path": odoo_api.menu_names(menu)}
                modules = [odoo_api.xmlid_module(menu)]
                names = {"menu": name}
                action = self._open_action(odoo_api.menu_action(menu))
        elif element == "screen" and asked.get("dialog") and model and odoo_api.readable(self.env, model):
            # a window opened above the screen: what it shows is all that is known of it
            thing = {"kind": "screen", "model": odoo_api.model_name(self.env, model)}
            modules = [getattr(self.env[model], "_original_module", None)]
            names = {"model": model}

        info = {}
        if thing:
            info["thing"] = _kept(thing)
        screen = self._screen(action, asked.get("menu"), names) if action else None
        if screen:
            info["screen"] = screen
            if element == "menu":
                screen["opened_by_menu"] = True
            if not modules:
                modules = [odoo_api.xmlid_module(action)]
        modules = [module for module in dict.fromkeys(modules) if module]
        said = odoo_api.modules_said(self.env, modules)
        # for the documentation: the module that made the thing (not those that changed it), then that
        # of its window; `base` last, as what it declares (a contact, a user) is shown by every application
        of_window = odoo_api.xmlid_module(action) if screen else None
        documented = [module for module in dict.fromkeys([*modules[:1], of_window]) if module]
        documented.sort(key=lambda module: module == "base")

        # what the search is asked: the thing as Odoo calls it, else as the page did, else the window
        label = (thing or {}).get("label") or asked.get("label") or (screen or {}).get("name")
        info["docs"] = self._docs(label, documented, names)
        if self._technical():
            names["modules"] = [module["name"] for module in said]
            info["technical"] = _kept(names)
        for module in said:
            del module["name"]  # the name people read is `title`
        if said:
            info["modules"] = [_kept(module) for module in said]
        return info

    # --- Who reads the technical names ----------------------------------------------

    @api.model
    def _technical(self):
        return odoo_api.has_group(self.env.user, TECHNICAL_GROUP) or odoo_api.in_debug()

    # --- A field --------------------------------------------------------------------

    def _field(self, model, path, view, view_id):
        found = odoo_api.field_of(self.env, model, path)
        if not found:
            return None, [], {}
        owner, name, facts = found
        arch = odoo_api.view_arch(self.env, model, view, view_id) if view else None
        in_view = odoo_api.field_in(arch, path) if arch is not None else {}
        thing = {
            "kind": "field",
            "label": facts.get("string") or name,
            "help": facts.get("help"),
            "type": facts.get("type"),
            "required": "always" if facts.get("required") else in_view.get("required"),
            "readonly": "always" if facts.get("readonly") else in_view.get("readonly"),
        }
        related = odoo_api.field_related(self.env, owner, name)
        if related:
            # the labels of the fields it is copied through, when the person may see them all
            copied = odoo_api.field_of(self.env, owner, related)
            thing["copied"] = self._labels(owner, related) if copied else True
        elif odoo_api.field_computed(self.env, owner, name):
            thing["computed"] = True
        choices = [str(label) for _value, label in facts.get("selection") or [] if label]
        if choices:
            thing["choices"] = choices[: odoo_api.MAX_CHOICES]
            thing["more_choices"] = max(0, len(choices) - odoo_api.MAX_CHOICES)
        if facts.get("relation"):
            thing["relation"] = odoo_api.model_name(self.env, facts["relation"])
        modules = odoo_api.field_modules(self.env, owner, name)
        names = {"model": owner, "field": name, "path": path if "." in path else None, "related": related}
        return thing, modules, names

    def _labels(self, model, path):
        """The label of each field of a path the person may see, outermost first."""
        labels = []
        names = path.split(".")
        for i in range(len(names)):
            _owner, name, facts = odoo_api.field_of(self.env, model, ".".join(names[: i + 1]))
            labels.append(facts.get("string") or name)
        return labels

    # --- A button -------------------------------------------------------------------

    def _button(self, model, name, view, view_id):
        if not odoo_api.readable(self.env, model):
            return None, [], {}
        arch = odoo_api.view_arch(self.env, model, view, view_id) if view else None
        said = odoo_api.button_in(arch, name) if arch is not None else None
        thing = {"kind": "button", **{key: (said or {}).get(key) for key in ("help", "title")}}
        if (said or {}).get("string"):
            thing["label"] = said["string"]
        if name.isdigit():
            # the number of an action: listened to only where the view of the person has that button
            opened = self._open_action(odoo_api.action_by_id(self.env, name)) if said is not None else None
            if not opened:
                return None, [], {}
            thing["opens"] = opened.name
            return thing, [odoo_api.xmlid_module(opened)], {"action": self._action_name(opened), "model": model}
        module = odoo_api.method_module(self.env, model, name) if not name.startswith("_") else None
        if said is None and not module:
            return None, [], {}  # neither a button of the view nor a method of the model
        return thing, [module], {"model": model, "method": name}

    # --- A window -------------------------------------------------------------------

    def _open_action(self, action):
        """`action`, when the person may be shown it; None otherwise."""
        return action if action and odoo_api.action_open_to(self.env, action) else None

    @api.model
    def _action_name(self, action):
        return odoo_api.xmlid_of(action) or f"action-{action.id}"

    def _screen(self, action, app, names):
        screen = {"name": action.name or ""}
        if action._name == "ir.actions.act_window":
            screen["help"] = odoo_api.help_text(action.help)
            screen["model"] = odoo_api.model_name(self.env, action.res_model)
            names.setdefault("model", action.res_model)
        menu = odoo_api.menus_to(self.env, action, app)
        if menu:
            screen["menu"] = odoo_api.menu_names(menu)
        names.setdefault("action", self._action_name(action))
        return _kept(screen) if screen["name"] else None

    # --- The documentation ----------------------------------------------------------

    @api.ormcache("self.env.lang", cache="templates")
    def _documented(self):
        """The pages the settings point to: kept until a view or a module changes, one copy per language."""
        return odoo_api.documented_settings(self.env)

    @api.ormcache(cache="templates")
    def _doc_roots(self):
        """Where the documentation of each module starts: the table shipped, then what the settings show."""
        by_module = {}
        for module, path, _label, _fields in self.with_context(lang=None)._documented():
            by_module.setdefault(module, []).append(path)
        roots = {module: odoo_api.doc_root_of(paths) for module, paths in by_module.items()}
        return {**_kept(roots), **odoo_api.doc_roots()}

    @api.model
    def _doc_root(self, module):
        """The page where the documentation of a module starts; that of the module it extends
        (`sale_management` is of `sale`) when it has none of its own."""
        roots = self._doc_roots()
        while module:
            if module in roots:
                return roots[module]
            module = module.rpartition("_")[0]
        return None

    def _docs(self, label, modules, names):
        base = odoo_api.doc_base(self.env.lang)
        docs = {"base": base, "language": odoo_api.doc_language(self.env.lang) or "en"}
        if label:
            docs["search"] = odoo_api.doc_search(base, label)
        of_setting = names.get("model") == "res.config.settings" and names.get("field")
        exact, settings = [], []
        for module, path, said, fields in self._documented():
            if of_setting and of_setting in fields:
                exact.append({"path": path, "label": said})
            elif module in modules and said and len(settings) < MAX_SETTINGS:
                settings.append({"path": path, "label": said})
        docs["exact"] = exact[:2]
        docs["settings"] = settings
        docs["root"] = next(filter(None, map(self._doc_root, modules)), None)
        return _kept(docs)
