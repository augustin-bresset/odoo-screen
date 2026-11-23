"""A place remarks point at, with a name the reader reads.

The key is the place a remark keeps (`place` of `screen.remark`), by names only,
so that remarks made at one place in different languages share it. The name
is said again for each reader, in their language: the screen as Odoo names
it, what is around, then the thing. Nobody writes a place: it is made with
the first remark made there, from that remark's members, and forgotten with
the last.
"""

from odoo import api, fields, models
from odoo.fields import Domain

from ..odoo_api import (
    action_name,
    field_strings,
    fields_named,
    model_name,
    models_named,
    screens_named,
    view_type_name,
)

# What a place keeps of the first remark made there, to be named.
MEMBERS = ("screen", "record_type", "view", "element", "field", "within", "label", "within_label", "dialog")
BETWEEN = " \u203a "  # as the page joins what is around a thing


class ScreenRemarkPlace(models.Model):
    _name = "screen.remark.place"
    _description = "Place remarks point at"
    _order = "key"
    _rec_name = "key"

    key = fields.Char("Key", required=True, readonly=True, index=True)
    screen = fields.Char("Screen", readonly=True)
    record_type = fields.Char("Kind of record", readonly=True)
    view = fields.Char("View", readonly=True)
    element = fields.Char("Pointed at", readonly=True)
    field = fields.Char("Field, column or button", readonly=True)
    within = fields.Char("Inside (names)", readonly=True)
    label = fields.Char("Label", readonly=True)
    within_label = fields.Char("Inside", readonly=True)
    dialog = fields.Char("Dialog", readonly=True)
    remark_ids = fields.One2many("screen.remark", "place_id", "Remarks", readonly=True)

    _key_unique = models.Constraint("UNIQUE(key)", "A place is made once.")

    @api.depends(*MEMBERS)
    @api.depends_context("lang")
    def _compute_display_name(self):
        for place in self:
            place.display_name = place._readable() or place.key

    def _readable(self):
        """The screen, what is around, the thing: each as Odoo says it in the reader's language when it can."""
        self.ensure_one()
        env = self.env
        strings = None
        if self.field and self.element in (False, "field", "column") and not self.dialog:
            # the fields of a dialog are another model's: there the page's label says the thing
            strings = field_strings(env, self.record_type, self.field)
        around = self.within_label or (BETWEEN.join(strings[:-1]) if strings else None)
        if self.element == "screen":
            thing = self.label if self.dialog else None  # the screen is said first; a dialog by its title
        else:
            thing = (strings[-1] if strings else None) or self.label or self.field
        parts = []
        for part in (self._screen_name(), around, thing):
            if part and (not parts or parts[-1] != part):
                parts.append(part)
        return BETWEEN.join(parts)

    def _screen_name(self):
        env = self.env
        if self.record_type:
            name = model_name(env, self.record_type)
            if name:
                view = view_type_name(env, self.view)
                return f"{name} ({view})" if view else name
        return action_name(env, self.screen) or self.record_type or self.screen

    def _search_display_name(self, operator, value):
        """A place is found by what its name says: the screen, the field, the labels, or its key."""
        if operator not in ("ilike", "=ilike", "like", "=like") or not isinstance(value, str) or not value:
            return super()._search_display_name(operator, value)
        env = self.env
        found = [Domain(name, operator, value) for name in ("key", "label", "within_label", "dialog")]
        models_found = models_named(env, operator, value)
        if models_found:
            found.append(Domain("record_type", "in", models_found))
        screens = screens_named(env, operator, value)
        if screens:
            found.append(Domain("screen", "in", screens))
        by_model = {}
        for model, name in fields_named(env, operator, value):
            by_model.setdefault(model, []).append(name)
        for model, names in by_model.items():
            # the field itself, or the last of a path; a path through another model is found by its key
            found.append(Domain("record_type", "=", model) & Domain("field", "in", names))
        return Domain.OR(found)

    @api.model
    def _for(self, described):
        """The places of these descriptions of remarks (a key and the members), made when new."""
        keys = list({d["key"] for d in described if d.get("key")})
        known = {place.key: place for place in self.search([("key", "in", keys)])}
        places = []
        for d in described:
            key = d.get("key")
            if not key:
                places.append(self.browse())
                continue
            if key not in known:
                known[key] = self.create({"key": key, **{m: d.get(m) or False for m in MEMBERS}})
            places.append(known[key])
        return places
