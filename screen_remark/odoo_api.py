"""The internals of Odoo this module reads, each in one place: here.

Written for Odoo 20. What moves from one version of Odoo to the next is
changed here, and nowhere else; the tests say whether the rules written
below still hold.
"""

import re


def signed_in(user):
    """Whether someone holds the session, and not the public user of the website."""
    return bool(user) and not user._is_public()


def group_xmlids(user):
    """Every group the person has, implied ones included, by external identifier, sorted.

    A group without an external identifier (made by hand in the database) is
    left out. Since Odoo 19, `group_ids` holds only the groups given by hand:
    the implied ones are in `all_group_ids`.
    """
    groups = user.all_group_ids.get_external_id()
    return sorted(xmlid for xmlid in groups.values() if xmlid)


def users_with_group(env, xmlid):
    """The active users who have a group, implied by another group or not, by external identifier."""
    group = env.ref(xmlid, raise_if_not_found=False)
    if not group:
        return env["res.users"]
    return env["res.users"].sudo().search([("all_group_ids", "in", group.id), ("share", "=", False)])


def bus_send(users, notification_type, message):
    """Send a message to the web client of each of these users, as Odoo does for its own notifications."""
    for user in users:
        user._bus_send(notification_type, message)


def param_int(env, key, default):
    """A system parameter, as a whole number; `default` when it is not set or not a number."""
    return env["ir.config_parameter"].sudo().get_int(key, default)


def set_param_int(env, key, value):
    env["ir.config_parameter"].sudo().set_int(key, int(value))


def model_name(env, model):
    """The name of a model in the language of the person, as Odoo says it; None for a model not installed."""
    if not model or model not in env:
        return None
    return env["ir.model"].sudo()._get(model).name or None


def field_strings(env, model, path):
    """The string of each field of a path (`line_ids.amount`) in the language of the person, outermost first.

    None when the model is not installed, or when a step of the path is not a
    field, or not a relation before the last.
    """
    if not model or not path or model not in env:
        return None
    strings = []
    names = path.split(".")
    for i, name in enumerate(names):
        field = env[model]._fields.get(name)
        if field is None or (i < len(names) - 1 and not field.relational):
            return None
        described = env[model].sudo().fields_get([name], ["string"])
        strings.append(described.get(name, {}).get("string") or name)
        if field.relational:
            model = field.comodel_name
            if model not in env:
                return None if i < len(names) - 1 else strings
    return strings


def field_string(env, model, path):
    """The string of the last field of a path, in the language of the person; None when it is not a field."""
    strings = field_strings(env, model, path)
    return strings[-1] if strings else None


def view_type_name(env, view):
    """A type of view as Odoo names it in the language of the person ("List"); the type itself when Odoo
    does not name it (a view a module adds), None for a client action, which is not a view."""
    if not view or view == "client":
        return None
    types = env["ir.ui.view"].sudo().fields_get(["type"], ["selection"])
    return dict(types.get("type", {}).get("selection") or []).get(view) or view


def _action_of(env, screen):
    """The action a screen of a remark names: by external identifier, by `action-<number>`, or by the tag of
    a client action. None when none of these is found (an action deleted, its module uninstalled)."""
    Actions = env["ir.actions.actions"].sudo()
    number = re.fullmatch(r"action-(\d+)", screen)
    if number:
        return Actions.browse(int(number.group(1))).exists() or None
    if "." in screen:
        try:
            model, res_id = env["ir.model.data"]._xmlid_to_res_model_res_id(screen, raise_if_not_found=False)
        except ValueError:
            model, res_id = None, None
        if model and res_id and model.startswith("ir.actions.") and model in env:
            found = env[model].sudo().browse(res_id).exists()
            if found:
                return found
    return env["ir.actions.client"].sudo().search([("tag", "=", screen)], limit=1) or None


def action_name(env, screen):
    """The name of the action a screen of a remark names, in the language of the person; None when not found."""
    if not screen:
        return None
    action = _action_of(env, screen)
    return (action.name or None) if action else None


def screens_named(env, operator, value):
    """The screens, as a remark keeps them, of the actions whose name matches, in the language of the person."""
    actions = env["ir.actions.actions"].sudo().search([("name", operator, value)])
    if not actions:
        return []
    screens = [f"action-{action_id}" for action_id in actions.ids]
    data = (
        env["ir.model.data"]
        .sudo()
        .search_read(
            [("model", "like", "ir.actions."), ("res_id", "in", actions.ids)], ["module", "name", "model", "res_id"]
        )
    )
    screens += [f"{d['module']}.{d['name']}" for d in data]
    clients = env["ir.actions.client"].sudo().search([("id", "in", actions.ids)])
    screens += [tag for tag in clients.mapped("tag") if tag]
    return screens


def models_named(env, operator, value):
    """The models whose name matches, in the language of the person."""
    return env["ir.model"].sudo().search([("name", operator, value)]).mapped("model")


def fields_named(env, operator, value):
    """The (model, field) whose string matches, in the language of the person."""
    found = env["ir.model.fields"].sudo().search_read([("field_description", operator, value)], ["model", "name"])
    return [(f["model"], f["name"]) for f in found]


def recompute(records, fname):
    """A stored field computed again for `records`, as when what it depends on changes.

    For the rows written before the rule of the field changed: Odoo does not
    compute a stored field again when only its code changes.
    """
    if records:
        records.env.add_to_compute(records._fields[fname], records)
        records.flush_recordset([fname])
