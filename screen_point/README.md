# Screen pointing

The base of the modules in which a person points at something on a screen
of Odoo. It finds the thing under the pointer, says where it is by the
names Odoo gives, and finds it again later. By itself it shows nothing: a
module built on it offers a **mode**, with its own button, its own panel,
its own words and its own colour. `screen_remark` is one.

It depends on `web` only, and keeps nothing on the server.

## What pointing is

- While a mode is on, nothing on the screen reacts: a click on "Confirm"
  points at it and never confirms. A band at the top says what to do;
  `Escape` or **Stop** ends the mode.
- What is outlined is the nearest thing under the pointer: a field (by
  itself or by its label), a button (also one that is greyed out), a
  column, a tab, a menu; else the part of the screen (the search, the page
  numbers, a line of a list, a card of a board, the title of a group); else
  the screen or the dialog itself. A press that moves draws an area.
- A click chooses the thing: the mode is told, and its panel is drawn. By
  touch, a first tap shows what would be chosen, and a button on the tag
  chooses it.
- One mode is on at a time: turning one on turns the other off.
- While the bar at the top cannot be reached (a window covers it, a screen
  is shown full), the button of each mode floats at the bottom right.

## A mode of your own

A module that depends on `screen_point` adds its mode from its own
service, and knows no other mode:

```js
import { addSystray, defineService } from "@screen_point/odoo";
import { _t } from "@web/core/l10n/translation";
import { InfoPanel, InfoSystray } from "./info_components";

defineService("screen_info", ["screen_point"], (env, { screen_point: pointing }) => {
    pointing.add({
        name: "screen_info", // its classes: o_screen_info_band, o_screen_info_outline...
        hint: _t("Point at what you wonder about, then click it."),
        here: _t("What is this?"), // the button of the tag, by touch
        word: _t("Info"), icon: "info", toggle: ".o_screen_info_toggle", // the button that floats
        Panel: InfoPanel, // drawn once a thing is chosen; no props
        areas: false, // a press that moves draws no area
        onOpen(zone) {}, onStart() {}, onStop() {}, // each may be left out
    });
    return { toggle: () => pointing.toggle("screen_info") };
});
addSystray("screen_info", InfoSystray, 31); // its button: class "o_screen_point o_screen_info_toggle"
```

- The service `screen_point` gives `state` (to follow with
  `useSharedState`): `mode` (the name of the one that is on, or null),
  `zone` (what is pointed at: `{el, also, element, name, label, within,
  hit}`, and for an area `{area, covers}`), `armed`, and `panel`, set while
  a thing is chosen: `{place, screenName, key}`. `place` is where the thing
  is, by names (see below); `key` tells it from any other place.
- `start(name)`, `stop()`, `toggle(name)`; `close()` leaves the thing
  chosen and goes on pointing; `canClick()` and `clickThrough()` give the
  thing its click, as without the mode, and leave the mode on.
- `viewAt(el, VIEW)`, of `@screen_point/odoo`, says the model and the type
  of the view an element is drawn in: in a window opened above a screen (a
  wizard, the form of a line), they are not those of `place`, which says
  the screen under it.
- Every element of a mode that is not inside its panel (its button in the
  bar, a menu it opens) carries the class `o_screen_point`: what carries it
  is never pointed at, and works while a mode is on.
- The colour is one line of the module's own style:
  `.o_screen_info_layer { --screen-point-colour: #7a4b8c; }`.

## The files

| File | What it holds |
|---|---|
| `zone.js` | what is under a point of the screen (`zoneAt`), an area (`areaAt`), a label, a window |
| `place.js`, `context.js` | where a thing is, by the names Odoo gives; what a screen declares it shows |
| `find.js` | a thing found again on its screen by those names (`findSpot`) |
| `click.js` | a click given to the page as a person gives it |
| `words.js` | the module's words for the kinds of things and for the parts of a screen |
| `point_service.js`, `point_overlay.js` | the modes, and what is drawn while one is on |
| `odoo_dom.js` | every class and attribute of Odoo the modules look for |
| `odoo.js` | what is taken from OWL and from the web client |

A place holds the action, the view, the model, the record of a form, the
menu, the address, the dialog, the kind of the thing, its name, its label,
what is around it (the tab, the list of a form, the group, a zone a suite
named), where in it the click was, and for an area where it ends and what
it holds. Never a value shown on the screen. `screen_remark`'s README says
how a suite names its own zones (`data-remark`) and declares what a screen
shows (`data-remark-where`, `data-remark-state`): the attributes kept the
name they had when remarking was the only mode.

## At a version jump of Odoo

Two files change, and no other:

- `static/src/odoo.js`: what is imported from OWL and from the web client,
  and how a module adds a service, a button in the bar, a component above
  every screen, a client action (`defineService`, `addSystray`,
  `addMainComponent`, `addAction`). Odoo 20 means to turn its services into
  plugins: that day, these four functions are what is written again.
- `static/src/odoo_dom.js`: the names Odoo writes in its pages. The canary
  of the browser tests (`tools/e2e/test_odoo_dom.py`) tries each of them on
  a form, a list, a board, a dialog and the top bar, and lists the ones
  that match nothing any more.

## Languages

English, French and Thai (`i18n/*.po`): the words of the kinds of things
("field", "column"), of the parts of a screen ("The search", "A card") and
**Stop**. The Thai is a draft until a Thai speaker reads it (`i18n/th.po`
says so at its top).
