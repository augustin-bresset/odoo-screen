"""The internals of Odoo this module reads, each in one place: here.

Written for Odoo 18. What moves from one version of Odoo to the next is
changed here, and nowhere else; the tests say whether the rules written
below still hold.
"""


def signed_in(user):
    """Whether someone holds the session, and not the public user of the website."""
    return bool(user) and not user._is_public()


def group_xmlids(user):
    """Every group the person has, implied ones included, by external identifier, sorted.

    A group without an external identifier (made by hand in the database) is
    left out. In Odoo 18, `groups_id` holds the implied groups too.
    """
    groups = user.groups_id.get_external_id()
    return sorted(xmlid for xmlid in groups.values() if xmlid)


def param_int(env, key, default):
    """A system parameter, as a whole number; `default` when it is not set or not a number."""
    value = env["ir.config_parameter"].sudo().get_param(key)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def set_param_int(env, key, value):
    env["ir.config_parameter"].sudo().set_param(key, int(value))


def model_name(env, model):
    """The name of a model in the language of the person, as Odoo says it; None for a model not installed."""
    if not model or model not in env:
        return None
    return env["ir.model"].sudo()._get(model).name or None
