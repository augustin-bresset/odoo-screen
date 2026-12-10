{
    "name": "Screen remarks",
    "summary": "Point at what troubles you on a screen, say it, and read the answer",
    "description": """
Anyone signed in turns on "Remark", points at a field, a button, a column,
a tab, a menu, a part of a screen or the whole of it, or drags around an area, says it in their own
words if they wish, and whether it stops them from working. A role reads
the remarks, newest first, each with the place it points at, named in the
reader's language, gives each its kind and answers; the author reads the
answer in "My remarks". "Go there" opens the screen of a remark with the
thing it points at outlined, and a point where the click was.

A remark keeps where it was pointed by the names Odoo gives (the action,
the model, the record, the view, the field, the tab and the list around
it), never a value shown on the screen in its place, but for what a screen
itself declares to be showing (the record it loaded, its tab, the line), which "Go there"
gives back to it. With it goes, as text, what the page showed: the fields and their values,
the line of a table pointed at. Those who answer make their own list of
types of remarks. The module changes nothing of
Odoo: turned off, it is not there.
""",
    "version": "20.0.1.8.0",
    "category": "Productivity",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["screen_point", "bus"],
    "data": [
        "security/screen_remark_security.xml",
        "security/ir.access.csv",
        "data/screen_remark_data.xml",
        "views/screen_remark_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "screen_remark/static/src/**/*",
        ],
    },
    "installable": True,
}
