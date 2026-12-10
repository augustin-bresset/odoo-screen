# Screen remarks

People point at what troubles them on a screen of Odoo and say it; a role
reads the remarks and answers them.

## For the people who use Odoo

- **Remark**, in the bar at the top, turns the mode on. Point at what
  troubles you and click it. Nothing on the screen reacts while the mode is
  on: a click on "Confirm" points at it and never confirms. `Escape` or
  **Stop** ends it.
- What is outlined is what the remark will be about, the nearest thing
  under the pointer: a field (by itself or by its label: both are outlined
  together), a button (also one that is greyed out), a column, a tab, a
  menu; else the part of the screen (the search, the page numbers, a line
  of a list, a card of a board, the title of a group); else the screen or
  the dialog itself.
- Or keep the button of the mouse down and drag: a rectangle is drawn from
  where you pressed to where you let go (a press that barely moves is a
  click). The remark is about that area: it is said with the part of the
  screen that holds it and the fields, columns and buttons whose middle, or
  whose label, is inside ("An area of Queue of lots, on Workshop: Weigh, Supplier"). An
  area with nothing named in it is kept too, to say something is missing
  there. One begun in a window stays in that window. `Escape` gives up the
  area being drawn. By mouse only: a finger that slides scrolls.
- A field of the page that holds the cursor keeps it, so a list it opened
  stays open and can be remarked; click in the remark to type. Turning the
  mode on does not take the cursor either.
- Say it in your own words if you wish (nothing is required: pointing is
  already a remark), tick **It stops me from working** if it does, and
  **Send**.
- **Click**, at the bottom right of the remark, gives what you pointed at
  its click, as if the mode were off, and leaves the mode on: a button that
  opens a window ("Prices") opens it, and you point at what is inside. The
  click goes to the exact element that was under the pointer. The remark is
  not sent; what you typed stays as a draft of that place, and comes back
  when you point at it again. It is offered also where what you pointed at
  has no name (a line of a table a screen draws itself, said as the window
  it is in). A screen the click opens (a line of a list opens its record)
  keeps the mode on.
- Each remark has a number, shown with `#` in the lists, the search, its
  page and My remarks: the way to name one in a message.
- The small arrow next to **Remark** opens **My remarks**: what you sent,
  whether it was read, and the answer. A count says when answers wait.
  **Go there** opens the screen of a remark with the thing outlined (see
  below).
- While a window covers the navbar (a dialog of Odoo, or a window a
  screen draws itself: a modal, a layer on the whole screen), or on a
  screen shown full, the button floats at the bottom right. A remark made
  in such a window is said with its title.
- By touch: a first tap shows what would be pointed at; tap **Remark
  here** to say something about it.

## For those who answer

A new remark pops up a notification (who, where, the first words) for those
who answer and are signed in, except its author; a count on **Remark** says
how many remarks no one has seen yet, and follows them as they are seen or
answered, live.

Give the group **Read and answer remarks** (category *Remarks*) to the
people who read and answer; nobody has it by default. They get the menu
**Remarks**: the remarks to deal with (received or seen), newest first,
each with when it was sent, the place it points at, what was said, by
whom, whether it stops them, its kind and its state; a board by state; and
on each remark **Seen**, **Answer** (the answer, and the kind of the
remark: unclear, missing, wrong, idea) and **Go there**.

The place is said in the reader's language, as Odoo says it: the screen
(the kind of record and its view, "Lot (List)", or the name of the
action), what is around the thing, then the thing ("Lot (Form) › Pieces ›
Amount"). Remarks made at one place share it whatever the language of
their authors: **Group by › Place** puts them together, and searching a
place finds it by any word of its name. What is around the thing and a
label Odoo does not know (a button, a zone) are said as the first author
read them. The names the place is kept by (`res.partner / form /
child_ids.email`) are in the column **Place (names)**, hidden by default.

Where a screen declared what it showed ("Model R123 › Labor", see
below), the remark says it, and **Go there** has the screen show it again
before outlining the thing.

For an area, **Go there** draws the rectangle again in the part of the
screen that held it; where that part is laid out differently now, it is
only near. The form of the remark lists what was in it.

**Go there** opens the screen of the remark and outlines the thing it
points at, found again by its names; the tab it is in is opened, and the
page scrolls to it. A point shows where the click was in it, on a thing
large enough to need one (a screen, a zone, a long field); a column is
outlined by its header, without a point. When the thing cannot be shown, a
note at the top says why: it was in a dialog that is not open (its title
is given; a screen that declares its state may open it again, and the thing
is then outlined in it), it is not on the screen now (it may show only
in some cases), or it is one of many (a line, a card: which one is not
kept, so the list or the board is outlined). A thing without a name is
found again by its label, so only on a screen in its author's language.
The page stays usable; `Escape` or the cross takes the outline away.

Nobody can change or delete what someone said. A remark is signed: its
author must find the answer.

## What a remark keeps

Where it was pointed, by the names Odoo gives (the action, the model, the
record of a form, the view, the field or button, its label, the dialog),
what is around it in the page (the tab, the list of a form, the group, a
zone a suite named), where in the thing the click was (as a share of its
width and of its height, never a position on the screen, which changes
with every screen), for an area where it ends and the names and labels of
what it holds, the author's words, whether it stops them, the
author's groups, and when. The sentence the author reads says the same:
"The column Amount, in Pieces, on Lots".

A screen may also declare what it shows (see below): those words, and the
state that shows it again, are kept as the screen gave them. The state
holds ids, flags and names only.

Apart from what a screen declares and the values below, never a value shown
on the screen: not in the place, its words or its label. A part of a screen that shows only
values (a card, a line, the path at the top, the name of the person in the
bar) is said in the module's own words ("A card"), under a name of the
module (`web.card`, `web.row`, `web.breadcrumb`...). The server sets the
author, the instant and the groups; it drops what does not pass its checks
(an address must stay inside Odoo: a path, without a space, a tab or a line
break; the page checks it again before it follows it) and refuses more than
20 remarks a minute from one person (`screen_remark.per_minute`).

The module depends on `screen_point`, which finds what is pointed at and
says where it is, and on `bus`, by which the server tells those who answer
of a new remark.

### Coming from a version before 20.0.1.8.0

Until then the module did the pointing itself. Update it as any module
(`-u screen_remark`, or **Upgrade** in Apps after **Update Apps List**):
Odoo installs `screen_point` with it, as it is now a dependency, and
nothing is to be moved in the database. The folder `screen_point` must be
in the `addons_path` beside this one; do not start Odoo on the new code
without updating, or the page of `screen_remark` asks for files of a
module that is not installed.

### The values shown then

With the remark goes what the page showed when it was pointed at, as lines
of text (`screen_values`): the title and the tabs open, the line of a table
pointed at (that line only), the fields with their values, those typed and
not saved too, the messages. It works on any screen, with nothing for the
screen to do; what a screen draws in a way of its own may be missed.

No password and no hidden field is read. The author and those who answer
read these values, and no one else, so those who answer may read there what
Odoo would not show them. It is cut at 80 lines and 4000 characters, and
kept as long as the remark.

### The types of remarks

Those who answer give each remark a type. They make their own list under
Remarks, Settings: add, rename, order, stop offering. A type remarks have
cannot be deleted; the remarks keep its code.

Remarks dealt with are deleted after 365 days
(`screen_remark.keep_done_days`, 0 keeps them).


## Screens a suite draws itself

On the standard views of Odoo (forms, lists, kanbans, dialogs) nothing has
to be written: the page names every field, column and button. A screen a
module draws with its own template (a client action) names nothing: there
a remark finds the fields and buttons by their label ("the button Weigh",
"the field Supplier"), even when the label is only drawn beside the field
or above it, and says which screen. A remark on such a screen has no
technical name: listing them shows where a screen could be marked.

To be precise there, name the zones people work in:

```xml
<div class="o_queue" data-remark="workshop.queue" data-remark-label="Queue of lots">
    ...
</div>
```

- `data-remark`: a stable name in English that says what the zone is for,
  not where it is drawn (`workshop.queue`, not `left_panel`).
- `data-remark-label`: what the person reads, when the zone's first heading
  does not say it. It may be translated; the name never is.
- A field or a button inside a named zone is still said as itself, and
  the zone as where it is: "The button Take the next, in Queue of lots".
  Its technical name is the zone's (`zone:workshop.queue`), so remarks made
  in a zone are found together whatever the language of their author. The
  text, the headings and the blank of a zone are the zone.
- A label is its field: by `for`, by wrapping the field, or drawn beside it.
- Start with the zones people work in all day; a screen left unmarked still
  receives remarks.

### A screen that loads things by itself

The address of a screen drawn by a module does not say which record it
loaded or which of its own tabs is open. It can say so, with two
attributes, and without depending on this module:

```xml
<div class="o_queue" t-att-data-remark-where="this.remarkWhere" t-att-data-remark-state="this.remarkState">
    <tr t-foreach="this.lines" t-as="line" t-key="line.id" t-attf-data-remark-where="Line {{ line_index + 1 }}">
```

- `data-remark-where`: the words the person reads, translated by the
  screen ("Lot L42 › Pieces"). On the screen's root, and on a part of it
  that is worth naming (a line of a table): they are joined, outermost
  first, and said after the remark's sentence.
- `data-remark-state`: JSON, `{"workshop.queue": {"lot": 42, "tab": "pieces"}}`,
  one key by screen, holding ids, flags and names (64 characters at most,
  letters, digits, `.`, `_`, `-`). The server drops anything else: never
  put there what is typed or read on the screen.
- Declare neither while the screen is loading: declare them once what
  they say is drawn.
- **Go there** leaves the state in `sessionStorage` under
  `screen_remark:restore`, then opens the screen. Read it in `setup()`,
  keep your own key, show what it says. The thing is outlined once the
  screen declares that state again; after 20 seconds, a note says it did
  not come back (a record deleted since), and nothing is outlined.

## Languages

English, French and Thai: the module's own translations (`i18n/*.po`), as
every Odoo module carries them, so that a person reads the module in the
language Odoo shows them. The Thai is a draft until a Thai speaker reads it
(`i18n/th.po` says so at its top).
