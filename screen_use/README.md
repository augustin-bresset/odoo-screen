# Screen use

Counts the use made of the screens of Odoo and of a suite built on it:
which windows are opened, which gestures are made in each, and which
gesture follows which. By profile and by day, never by person nor by hour.

Off until the system parameter `screen_use.enabled` is `True`. Read "Before
turning it on" first.

## What is counted

A **gesture** is something a person does in a window:

| Kind | What | Its window | Declared? |
|---|---|---|---|
| `method` | a method a screen calls on a model | the one the module names | by the module of the suite |
| `button` | a button of a form or a list of Odoo | the model of the view | no |
| `action` | a window opened | the action itself, by its external identifier (a client action without one: its tag) | no |

The reads and writes every screen makes (`search_read`, `web_save`,
`onchange`...) are not gestures: a method is counted only when its model
declares it.

A **count** is one row: on this day, the people of this profile made this
gesture this many times just after that other one (`after_id`; empty for
the first gesture of a page, or after `screen_use.pause_minutes` without
one). `count` is the times it was done, `refused` the times Odoo told the
person no (an error shown: `UserError`, a validation, an access refused).
A method that answers a refusal without raising an error counts as done:
the module does not read what a method answers.

A **profile** is a set of groups: everyone who holds exactly the same
groups is counted together.

## Declaring the gestures of a module

On the model the screen calls, name each method a person triggers, with the
window it is made in:

```python
class LotMovement(models.Model):
    _inherit = "lot.movement"

    _screen_use = {
        "scan": "workshop.action_scan",
        "check_out": "workshop.action_scan/check",
    }
```

- The window is the external identifier of the action that opens the
  screen, then `/part` for a tab or a panel of it. It is kept as written.
- A method that loads what a tab shows is declared like any other: it is
  how a tab opened is counted.
- A method has one window: called from two screens, it is counted under
  the one declared.
- Several modules may each declare methods of one model; the last
  installed wins for a method declared twice.
- `_screen_use` is a class attribute Odoo does not read. The suite does
  not depend on this module, and runs the same without it.

## How it counts

The page counts. It follows what it asks of the server, keeps the gestures
and the one each follows, and hands its counts over once a minute, and
when it is hidden or leaves (`/screen_use/note`). The server checks that each gesture exists
in this database (a method declared, a public method of a model, an
action), finds the profile of the person from their session, and adds to
the rows of the day. Only those who work in Odoo (the internal users) are
counted: someone of the portal is answered, and nothing is kept.

- **It changes nothing of Odoo**: no controller, view or method of another
  module is extended. Removed, Odoo is as before.
- **It cannot fail a screen**: the gestures are counted after their answer
  came, in the page; handing over is a request of its own, whose failure
  shows nothing and is logged.
- **It costs a request a minute per open page**, and no memory on the
  server between two requests. A page keeps at most 2 000 pairs, the
  server takes 500 at a time, 10 000 times for one pair and 30 000 times
  in all: past that, the rest of what was sent is dropped. A row stops at
  2 147 483 647, what its column holds.
- A page that leaves hands over what it has, as far as the browser lets
  it: a browser killed, a network lost, or a browser that drops the last
  request of a page loses what was not handed over, a minute at most. These are counts of use, not an
  account.
- Only what is done in the web client is counted: a script calling the
  same methods from outside is not a gesture.
- Two tabs are two threads: a gesture follows the one before in the same
  tab.

## What is kept, and for how long

| Model | What | Grows |
|---|---|---|
| `screen.use.gesture` | `window`, `kind`, `model`, `name` | with the code of the suite |
| `screen.use.profile` | `name`, `key`, `groups` | with the sets of groups people hold |
| `screen.use.count` | `span`, `day`, `profile_id`, `gesture_id`, `after_id`, `count`, `refused`, `days` | by at most one row per profile and pair of gestures that followed each other that day |

No user, no record, no value, no instant finer than the day: the rows are
written without their author and without their date of writing (the
tables have no `create_uid`, `create_date`, `write_uid`, `write_date`; an
update drops them from a database that had them). Only those given the
group *Read the use of the screens* read them, and nobody writes them.

Each night the days older than `screen_use.keep_days` (180) are summed by
month, once the month is whole: one row per month, profile and pair
(`span` `month`, `day` its first day, `days` the days the pair was made
on). `screen_use.keep_months` (0: for ever) forgets the months. Gestures
and profiles nothing counts any more are deleted.

## Before turning it on

Say to the people who work in Odoo, in their words:

> The software counts which screens and which buttons are used, to find
> what is never used and what is hard to use. It keeps how many times a
> day, for each kind of account (the set of roles), which action follows
> which. It does not keep who did it, on which order or piece, what was
> typed, nor at what time. After six months only the totals of the month
> remain.

And know this before saying it: **a profile held by one person names that
person.** Where each job has its own role and one holder, "by profile" is
by person for those jobs. Either say so, or give the people concerned a
common role before turning it on.

## Reading the counts

Give the group **Read the use of the screens** (category *Screen use*) to
those who read the counts; nobody has it by default, not even the
administrators. They get the menu **Screen use**: a
table of the screens by profile, a chart, and the list of the counts, with
filters (refused, windows opened, declared gestures, buttons of Odoo) and
groupings (screen, window, gesture, the gesture before, profile, day,
month). A profile is named by the groups given by hand to the first person
counted in it. Nobody else sees the menu nor reads the counts.


## Tests

`tools/test.sh screen_use` (the server) and `tools/e2e/run.sh test_use.py`
(the page, in a browser).
