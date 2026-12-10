"""The internals of Odoo this module reads, each in one place: here.

Written for Odoo 20. What moves from one version of Odoo to the next is
changed here, and nowhere else; the tests say whether the rules written
below still hold.
"""

DECLARED = "_screen_use"  # on a model of a suite: {method: window}


def is_internal(user):
    """Whether the person works in Odoo: not the public user of the website, nor someone of the portal."""
    return bool(user) and user._is_internal()


def group_xmlids(user):
    """Every group the person has, implied ones included, by external identifier, sorted.

    A group without an external identifier (made by hand in the database) is
    left out. Since Odoo 19, `group_ids` holds only the groups given by hand:
    the implied ones are in `all_group_ids`.
    """
    groups = user.all_group_ids.get_external_id()
    return sorted(xmlid for xmlid in groups.values() if xmlid)


def given_group_names(user):
    """The names of the groups the person was given by hand, sorted: what an administrator reads of a profile.

    Since Odoo 19, `group_ids` holds only those; the ones they imply are in `all_group_ids`.
    """
    return sorted(user.sudo().with_context(lang=None).group_ids.mapped("display_name"))


def param_int(env, key, default):
    """A system parameter, as a whole number; `default` when it is not set or not a number."""
    return env["ir.config_parameter"].sudo().get_int(key, default)


def param_true(env, key):
    """Whether a system parameter is set to True."""
    return (env["ir.config_parameter"].sudo().get_str(key) or "").strip().lower() == "true"


def set_param(env, key, value):
    env["ir.config_parameter"].sudo().set_str(key, str(value))


def declared_gestures(env):
    """What the modules declare: {(model, method): window}.

    A model names its gestures in the class attribute `_screen_use`. Several
    modules may extend one model, each with its own: Odoo builds the model
    from their classes, so every class of the model is read, the last
    installed last.
    """
    found = {}
    for name, model_class in env.registry.models.items():
        for base in reversed(model_class.mro()):
            declared = vars(base).get(DECLARED)
            if isinstance(declared, dict):
                for method, window in declared.items():
                    if isinstance(method, str) and isinstance(window, str) and window:
                        found[(name, method)] = window
    return found


def has_public_method(env, model, name):
    """Whether a button of a view could call this: a method of the model that is not private."""
    return model in env and not name.startswith("_") and callable(getattr(type(env[model]), name, None))


def is_action(env, name):
    """Whether a window names an action of this database: by external identifier, or by the tag of a client action."""
    if "." in name:
        try:
            model, res_id = env["ir.model.data"].sudo()._xmlid_to_res_model_res_id(name, raise_if_not_found=False)
        except ValueError:
            model, res_id = None, None
        if model and res_id and model.startswith("ir.actions."):
            return True
    return bool(env["ir.actions.client"].sudo().search_count([("tag", "=", name)], limit=1))
