{
    "name": "Screen pointing",
    "summary": "Point at a thing on a screen and say where it is: the base of the modules that do",
    "description": """
The base of the modules in which a person points at something on a screen
of Odoo: a field, a button, a column, a tab, a menu, a part of a screen or
the whole of it, or an area dragged around. It finds the nearest thing under
the pointer, says it by the names Odoo gives (the action, the model, the
view, the field, the tab and the list around it), never by a value shown on
the screen, and finds it again later by those names.

By itself it shows nothing: a module built on it offers a mode, with its
own button, its own panel and its own colour. One mode is on at a time. The
module changes nothing of Odoo: with no mode on, it is not there.
""",
    "version": "20.0.1.0.0",
    "category": "Productivity",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["web"],
    "assets": {
        "web.assets_backend": [
            "screen_point/static/src/**/*",
        ],
    },
    "installable": True,
}
