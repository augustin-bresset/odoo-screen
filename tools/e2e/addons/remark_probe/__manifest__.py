{
    "name": "Remark probe",
    "summary": "Screens made to be pointed at: the end-to-end tests of screen_remark only",
    "version": "20.0.1.0.0",
    "license": "LGPL-3",
    "author": "augustin-bresset",
    "depends": ["web"],
    "data": [
        "security/ir.access.csv",
        "views/probe_views.xml",
        "data/probe_data.xml",
    ],
    "assets": {"web.assets_backend": ["remark_probe/static/src/**/*"]},
    "installable": True,
}
