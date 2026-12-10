{
    "name": "Screen use",
    "summary": "Count which windows are used and which gesture follows which, by profile and by day",
    "description": """
Counts the use made of the screens: which windows are opened, which
gestures are made in each, and which gesture follows which. The modules of
a suite declare their gestures (the methods a person calls from a screen,
each with its window); the buttons and the actions of Odoo's own views are
counted without declaring anything.

What is kept is a count per day, per profile (a set of groups, never a
person) and per pair of gestures that followed each other: no user, no
record, no value, no hour. Old days are summed by month. Nothing is counted
until the system parameter screen_use.enabled is True. Those given
the group Read the use of the screens read the counts in the menu Screen use.

The module changes nothing of Odoo: the page counts what it asks of the
server and hands its counts over once a minute. Turned off, it is not
there.
""",
    "version": "20.0.1.1.1",
    "category": "Productivity",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["web"],
    "data": [
        "security/screen_use_security.xml",
        "security/ir.access.csv",
        "data/screen_use_data.xml",
        "views/screen_use_views.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "screen_use/static/src/**/*",
        ],
    },
    "installable": True,
}
