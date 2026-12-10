# Screen information

People point at a thing on a screen of Odoo and read what it is: its help,
what it holds, the module it comes from, the window it is on, and where the
documentation of Odoo speaks of it.

Nobody writes any of it. Everything shown is what Odoo and its modules
already say of themselves, put where the question is asked.

## For the people who use Odoo

- **What is this?**, in the bar at the top, turns the mode on. Point at
  what you wonder about and click it: a field (by itself or by its label),
  a column, a button, a tab, a menu, a window. Nothing on the screen reacts
  while the mode is on: a click on "Confirm" points at it and never
  confirms. `Escape` closes the panel, then ends the mode; so does **Stop**.
- The panel says, each part only when there is something to say:
  1. the thing, as the page calls it, and what kind of thing it is;
  2. its help: the one Odoo shows when the pointer rests on it;
  3. for a field, in plain words: what it holds ("A date.", "One record of
     Contact, chosen among those that exist."), the choices of a list,
     whether it must be filled in, whether Odoo works it out by itself or
     copies it from another field, whether it can be changed;
  4. **Comes from**: the module that made it, its summary, its author, and
     a link to its website when the author is not Odoo; then the modules
     that changed it;
  5. **The window**: its name, its description, and the menu that leads to
     it;
  6. **In the documentation of Odoo**: three links at most (see below);
  7. **Technical names**, for those who may read them (see below).
- **Click**, at the bottom of the panel, gives what you pointed at its
  click, as if the mode were off, and leaves the mode on: a button that
  opens a window opens it, and you point at what is inside.
- With **Remark** (`screen_remark`) installed too, one mode is on at a
  time: turning one on turns the other off. Neither needs the other.
- By touch: a first tap shows what would be pointed at; tap **What is
  this?** on the tag to read about it.

## Where each thing said comes from

| What is said | Where it is read |
|---|---|
| The label, the kind, what is around | the page, by `screen_point` |
| The help of a field, its type, its choices, required, read-only | `fields_get`, asked as the person |
| Required or read-only "in some cases" | the view Odoo gives the person: `required` and `readonly` written on the field there |
| Worked out by Odoo, copied from another field | the field itself (`compute`, `related`) |
| The help of a button, the window it opens | the view Odoo gives the person (`help`, `title`); the action |
| The modules | the modules that declare the field, the module that wrote the method, the module that made the action or the menu; then `ir.module.module` |
| The window | the action: its name, its `help` as plain lines; the menu the person sees that opens it |
| The pages of the documentation | the settings (`documentation="…"`), and the index shipped with the module |

All of it is automatic and exact, but one line: the link said **Related,
perhaps** is a guess (see below).

## The documentation

Links only: no text of the documentation is copied (it is under CC BY-SA).
They are built as Odoo builds its own:
`https://www.odoo.com/documentation/<version>`, the version being that of
the server (`20.0`, or `master` before a release), then the folder of the
person's language when the documentation is published in it (`/fr`,
`/pt_BR`...). Best first, three at most:

1. **The page of the setting**: exact. The settings of Odoo name their page
   (`<setting documentation="/applications/…">`). The field of a setting
   gets that page; a thing called as a setting of its module ("Pricelists")
   gets the page of that setting. Paths inside the documentation only: an
   address that leads elsewhere is dropped.
2. **Related, perhaps**: a guess. The label of the thing, then the name of
   its window, is compared with the titles of the pages and of the headings
   of the documentation, without case, accents or a plural `s`. A match is
   kept only when it is strong: the same words, under the page of the module
   or, for a page and a label of two words at least, anywhere; a page of the
   module whose title begins with the label; most of the same words, under
   the page of the module. A label of one word ("Name", "Date") is matched
   under the page of its module only. Better no link than a wrong one: most
   fields get none.
3. **The documentation of** the application: where the pages of the module
   start. From a table shipped with the module (`data/doc_roots.json`), else
   where most of the pages named by the settings of the module are; a module
   that has neither gets that of the module it extends (`sale_management`
   that of `sale`).
4. **Search the documentation**: always there, the label of the thing given
   to the search of the documentation.

### The index

`static/docs/en.json` and `fr.json` hold the title and the address of the
pages of the applications and of their headings (about 250 KB each, loaded
by the page the first time an answer needs them, and never before). They
are written by `tools/docs_index.py`, from the list the documentation
publishes of itself (`objects.inv`, one per language):

```
tools/docs_index.py                          # 20.0, en and fr
tools/docs_index.py --languages en fr th     # more languages
```

Run it again when the documentation has moved. In a language without an
index (all but English and French as shipped), there is no "Related" link,
and the page of the application has no title; the other links are the same.
The index is that of one version: on a server of another version, a page it
names may have moved.

## Who reads what

- People who work in Odoo (internal users) only: a portal user is answered
  nothing.
- A person reads only about what Odoo lets them see. The field is asked of
  `fields_get` as them: a field their groups hide is, for the module, not
  there, and the answer is the same as for a name that does not exist. A
  model they may not read, a window kept for other groups, a menu they do
  not see, a button the view takes out for them: nothing is said of it.
- Never a value: no record is read. The place sent by the page holds names
  only (the action, the model, the type of view, the kind of the thing, its
  name, its label); what does not look like such a name is dropped.
- Read as the system, and nothing else: which modules declare a field or a
  model, what a module says of itself (name, summary, author, website), the
  name of a model, the name, the description and the views of an action,
  and the pages the settings point to. A person may not read these tables,
  and what is taken from them is what every module publishes.
- **Technical names** (the model, the field and the field it copies, the
  method, the action, the menu, the modules) are shown to the group **Read
  the technical names** (category *Screen information*; nobody has it by
  default), and to anyone in developer mode, where Odoo shows them already.

## Limits

- What a field must be or may be is said from the model and from what the
  view writes on the field. A rule written elsewhere (a constraint in the
  code, a field made read-only by a state of its record through the code)
  is not seen.
- A thing a screen draws itself (a client action) has no name Odoo knows:
  the panel says its label, the window and the search.
- In a window opened above a screen (a wizard, the form of a line), the
  field is that of the window, and the window under it is not described;
  the action of the window itself is not known, so its description is not
  shown.
- A module says of itself what its author wrote: an empty summary stays
  empty.
- What past remarks said of a place is not shown here.

## The files

| File | What it holds |
|---|---|
| `models/screen_info.py` | `about(place)`: the one call, what is listened to of a place, what is answered |
| `odoo_api.py` | every read of the internals of Odoo, those made as the person apart from those made as the system |
| `data/doc_roots.json`, `static/docs/` | written by `tools/docs_index.py` |
| `static/src/info_service.js` | the mode, the answers kept, the index loaded once |
| `static/src/info_panel.js`, `words.js` | the panel, and the plain words for what Odoo says in names |
| `static/src/match.js` | which pages go with a label: plain code, tested by itself |
| `static/src/odoo.js` | what is taken from the web client, beside what `screen_point` takes |

The pages the settings point to and the table of the modules are kept in
memory (`ormcache`) until a view or a module changes.

## Languages

English and French (`i18n/*.po`). The Thai file is there and empty: the
module reads in English for a Thai speaker until one writes it.
