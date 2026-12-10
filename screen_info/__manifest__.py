{
    "name": "Screen information",
    "summary": "Point at a thing on a screen and read what it is, where it comes from and where it is documented",
    "description": """
Anyone signed in turns on "What is this?", points at a field, a column, a
button, a tab, a menu or a window, and reads beside it what it is: its help,
what kind of value it holds and whether it must be filled, the module it
comes from, the window it is on with its menu, and where the documentation
of Odoo speaks of it.

Nobody writes any of it: it is what Odoo and its modules already say of
themselves (the help of a field, the description of a window, the summary of
a module, the pages the settings point to), put where the question is asked.
A person reads only about what they may see, and never a value. The module
changes nothing of Odoo: turned off, it is not there.
""",
    "version": "20.0.1.0.0",
    "category": "Productivity",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["screen_point"],
    "data": [
        "security/screen_info_security.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "screen_info/static/src/**/*",
        ],
    },
    "installable": True,
}
