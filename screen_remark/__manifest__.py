{
    "name": "Screen remarks",
    "summary": "Point at what troubles you on a screen, say it, and read the answer",
    "description": """
Anyone signed in turns on "Remark", points at a field, a button, a column,
a menu or a whole screen, says it in their own words if they wish, and
whether it stops them from working. A role reads the remarks, grouped by
the place they point at, gives each its kind and answers; the author reads
the answer in "My remarks".

A remark keeps where it was pointed by the names Odoo gives (the action,
the model, the record, the view, the field), never a value shown on the
screen. The module changes nothing of Odoo: turned off, it is not there.
""",
    "version": "18.0.1.0.0",
    "category": "Productivity",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["web"],
    "data": [
        "security/screen_remark_security.xml",
        "security/ir.model.access.csv",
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
