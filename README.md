# odoo-screen

Odoo modules about the screens people work on: what troubles them there,
and which screens they use.

| Module | What it does |
|---|---|
| `screen_point` | The base of the modules where a person points at something on a screen: finds the thing under the pointer, says where it is by the names Odoo gives, finds it again; shows nothing by itself |
| `screen_remark` | People point at what troubles them on a screen (a field, a button, a column, an area) and say it; a role reads the remarks, each with the place it points at, and answers |
| `screen_info` | People point at a thing on a screen and read what it is: its help, what it holds, the module it comes from, the window it is on, and where the documentation of Odoo speaks of it; nobody writes any of it |
| `screen_use` | Counts which windows are used and which gesture follows which, by profile and by day, never by person |

`screen_use` and `screen_point` depend on `web` only, `screen_remark` on
`screen_point` and `bus`, `screen_info` on `screen_point`: installing one
installs `screen_point`, and neither needs the other. None
changes anything of Odoo: turned off, it is not there. Each has its own
README.

One branch per major version of Odoo: `20.0` and `18.0`. A change is made
on `20.0`; `18.0` is kept as it was. What differs between the versions is
in each module's `odoo_api.py` and `static/src/odoo.js`; the names Odoo
writes in its pages are in `screen_point/static/src/odoo_dom.js`.

## Install

Add this folder to the `addons_path` of Odoo, update the list of apps, and
install the module wanted.

## License

LGPL-3. See `LICENSE`.
