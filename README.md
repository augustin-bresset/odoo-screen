# odoo-screen

Odoo modules about the screens people work on: what troubles them there,
and which screens they use.

| Module | What it does |
|---|---|
| `screen_remark` | People point at what troubles them on a screen (a field, a button, a column, an area) and say it; a role reads the remarks, each with the place it points at, and answers |
| `screen_use` | Counts which windows are used and which gesture follows which, by profile and by day, never by person |

`screen_use` depends on `web` only, `screen_remark` on `web` and `bus`;
each is installed on its own. Neither
changes anything of Odoo: turned off, it is not there. Each has its own
README.

One branch per major version of Odoo: `20.0` and `18.0`. A change is made
on `20.0`; `18.0` is kept as it was. What differs between the versions is
in each module's `odoo_api.py` and `static/src/odoo.js`.

## Install

Add this folder to the `addons_path` of Odoo, update the list of apps, and
install the module wanted.

## License

LGPL-3. See `LICENSE`.
