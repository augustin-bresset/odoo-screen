"""The use of the screens, counted.

A gesture is something a person does in a window: a method a module
declares, a button of a view of Odoo, a window opened. A count says how
many times, on one day, the people of one profile made a gesture just
after another. Nothing here names a person, a record or a value, and no
instant is finer than the day: the models keep neither who wrote a row nor
when (`_log_access`).

The page counts and hands its counts over (`_note`); nobody writes these
models otherwise.
"""

import hashlib
import re

import psycopg2
from odoo import api, fields, models

from ..odoo_api import (
    declared_gestures,
    given_group_names,
    group_xmlids,
    has_public_method,
    is_action,
    is_internal,
    param_int,
    param_true,
)

NAME = re.compile(r"^[A-Za-z0-9_.:-]{1,200}$")  # an identifier of Odoo
MOST_ROWS = 500  # the pairs one page may hand over at once
MOST_TIMES = 10000  # the times one pair may be counted at once
MOST_ADDED = 30000  # the times one page may add at once: a gesture a second, kept for a working day
MOST_COUNT = 2**31 - 1  # what a row holds at most: the column is a whole number of 32 bits
ACTIONS = "ir.actions.actions"  # the model of a window opened


class ScreenUseGesture(models.Model):
    _name = "screen.use.gesture"
    _description = "Gesture made in a window"
    _log_access = False  # neither who made the row, nor when
    _order = "window, kind, model, name"

    window = fields.Char(required=True, index=True, readonly=True)
    kind = fields.Selection(
        [("method", "Method"), ("button", "Button"), ("action", "Window opened")], required=True, readonly=True
    )
    model = fields.Char(required=True, readonly=True)
    name = fields.Char(required=True, readonly=True)

    _gesture_unique = models.Constraint("UNIQUE(kind, model, name)", "A gesture is kept once.")

    @api.depends("window", "kind", "model", "name")
    def _compute_display_name(self):
        for gesture in self:
            gesture.display_name = (
                gesture.name if gesture.kind == "action" else f"{gesture.window}: {gesture.model}.{gesture.name}"
            )


class ScreenUseProfile(models.Model):
    _name = "screen.use.profile"
    _description = "Set of groups the people counted together hold"
    _rec_name = "name"
    _log_access = False  # neither who made the row, nor when

    name = fields.Char(readonly=True)  # the groups given by hand to the first person counted in it
    key = fields.Char(required=True, readonly=True)
    groups = fields.Text(readonly=True)

    _key_unique = models.Constraint("UNIQUE(key)", "A profile is kept once.")

    @api.model
    def _of(self, user):
        """The profile of a person: found, or made, from the groups they hold."""
        groups = "\n".join(group_xmlids(user))
        key = hashlib.sha256(groups.encode()).hexdigest()[:32]
        found = self.search([("key", "=", key)], limit=1)
        return found or self._made({"key": key, "groups": groups, "name": ", ".join(given_group_names(user))})

    def _made(self, values):
        """A row made, or empty when another page made it at the same instant: it is found the next time."""
        try:
            with self.env.cr.savepoint():
                return self.create(values)
        except psycopg2.IntegrityError:
            return self.browse()


class ScreenUseCount(models.Model):
    _name = "screen.use.count"
    _description = "Times a gesture was made after another, on a day, by a profile"
    _order = "day desc, count desc"
    _log_access = False  # neither who made the row, nor when

    span = fields.Selection([("day", "Day"), ("month", "Month")], required=True, default="day", readonly=True)
    day = fields.Date(required=True, index=True, readonly=True)  # of a month: its first day
    profile_id = fields.Many2one("screen.use.profile", required=True, ondelete="cascade", readonly=True)
    gesture_id = fields.Many2one("screen.use.gesture", required=True, ondelete="cascade", index=True, readonly=True)
    after_id = fields.Many2one("screen.use.gesture", ondelete="cascade", readonly=True)
    count = fields.Integer(readonly=True)  # the times it was done
    refused = fields.Integer(readonly=True)  # the times the person was told no
    days = fields.Integer(default=1, readonly=True)  # the days it was made on: 1, or those of the month

    _pair_unique = models.Constraint(
        "UNIQUE NULLS NOT DISTINCT (span, day, profile_id, gesture_id, after_id)",
        "A pair of gestures is counted in one row per day and profile.",
    )

    @api.model
    def _page_settings(self):
        """What a page needs to count: nothing when counting is off."""
        if not param_true(self.env, "screen_use.enabled"):
            return {"enabled": False}
        return {
            "enabled": True,
            "pause": param_int(self.env, "screen_use.pause_minutes", 30),
            "gestures": sorted(f"{model}.{method}" for model, method in declared_gestures(self.env)),
        }

    @api.model
    def _note(self, user, sent):
        """Add what a page counted to the rows of today, for the profile of `user`.

        `sent` is a list of `{kind, model, name, after, count, refused}`,
        `after` being `{kind, model, name}` or nothing. What names no gesture
        of this database is dropped: a page is not believed on what exists.
        Only who works in Odoo is counted. Past `MOST_ADDED` times in all,
        the rest of what was sent is dropped.
        """
        if not param_true(self.env, "screen_use.enabled") or not is_internal(user) or not isinstance(sent, list):
            return 0
        profile = self.env["screen.use.profile"]._of(user)
        if not profile:
            return 0
        declared = declared_gestures(self.env)
        known = {}
        added = {}
        room = MOST_ADDED
        for item in sent[:MOST_ROWS]:
            if not room:
                break
            if not isinstance(item, dict):
                continue
            gesture = self._gesture(item, declared, known)
            if not gesture:
                continue
            after = self._gesture(item.get("after"), declared, known) if item.get("after") else None
            count = min(self._times(item.get("count")), room)
            refused = min(self._times(item.get("refused")), room - count)
            if not count and not refused:
                continue
            room -= count + refused
            total = added.setdefault((gesture, after), [0, 0])
            total[0] += count
            total[1] += refused
        if not added:
            return 0
        day = fields.Date.context_today(self.with_user(user))
        rows = [
            (day, profile.id, gesture, after, count, refused) for (gesture, after), (count, refused) in added.items()
        ]
        self.env.cr.execute(
            """
            INSERT INTO screen_use_count (span, day, profile_id, gesture_id, after_id, count, refused, days)
            SELECT 'day', r.day::date, r.profile, r.gesture, r.after, r.count, r.refused, 1
              FROM unnest(%s::text[], %s::int[], %s::int[], %s::int[], %s::int[], %s::int[])
                   AS r(day, profile, gesture, after, count, refused)
            ON CONFLICT (span, day, profile_id, gesture_id, after_id)
            DO UPDATE SET count = LEAST(screen_use_count.count::bigint + EXCLUDED.count, %s),
                          refused = LEAST(screen_use_count.refused::bigint + EXCLUDED.refused, %s)
            """,
            [
                *(list(column) for column in zip(*((str(r[0]), *r[1:]) for r in rows), strict=True)),
                MOST_COUNT,
                MOST_COUNT,
            ],
        )
        self.invalidate_model()
        return len(rows)

    @staticmethod
    def _times(value):
        return min(value, MOST_TIMES) if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0

    def _gesture(self, sent, declared, known):
        """The identifier of the gesture a page names, made if it is new; None when it names nothing here."""
        if not isinstance(sent, dict):
            return None
        kind, model, name = sent.get("kind"), sent.get("model"), sent.get("name")
        if kind == "action":
            model = ACTIONS
        if not all(isinstance(part, str) and NAME.match(part) for part in (model, name)):
            return None
        key = (kind, model, name)
        if key not in known:
            if kind == "method":
                window = declared.get((model, name))
            elif kind == "button":
                window = model if has_public_method(self.env, model, name) else None
            elif kind == "action":
                window = name if is_action(self.env, name) else None
            else:
                window = None
            known[key] = self._kept(kind, model, name, window) if window else None
        return known[key]

    def _kept(self, kind, model, name, window):
        Gesture = self.env["screen.use.gesture"]
        gesture = Gesture.search([("kind", "=", kind), ("model", "=", model), ("name", "=", name)], limit=1)
        if not gesture:
            try:
                with self.env.cr.savepoint():
                    gesture = Gesture.create({"kind": kind, "model": model, "name": name, "window": window})
            except psycopg2.IntegrityError:
                return None  # another page made it at the same instant: counted from the next time
        elif gesture.window != window:
            gesture.window = window  # the module moved the method to another window
        return gesture.id

    @api.model
    def _sum_old(self):
        """Sum the days older than `screen_use.keep_days` by month, and forget what nothing counts any more."""
        keep_days = param_int(self.env, "screen_use.keep_days", 180)
        keep_months = param_int(self.env, "screen_use.keep_months", 0)
        today = fields.Date.context_today(self)
        cr = self.env.cr
        if keep_days > 0:
            # whole months only: a month is summed once its last day is old enough
            cr.execute(
                """
                WITH old AS (
                    DELETE FROM screen_use_count
                     WHERE span = 'day' AND day < date_trunc('month', %(today)s::date - %(keep_days)s)::date
                 RETURNING day, profile_id, gesture_id, after_id, count, refused
                )
                INSERT INTO screen_use_count (span, day, profile_id, gesture_id, after_id, count, refused, days)
                SELECT 'month', date_trunc('month', day)::date, profile_id, gesture_id, after_id,
                       LEAST(sum(count), %(most)s), LEAST(sum(refused), %(most)s), count(DISTINCT day)
                  FROM old
                 GROUP BY 2, profile_id, gesture_id, after_id
                ON CONFLICT (span, day, profile_id, gesture_id, after_id)
                DO UPDATE SET count = LEAST(screen_use_count.count::bigint + EXCLUDED.count, %(most)s),
                              refused = LEAST(screen_use_count.refused::bigint + EXCLUDED.refused, %(most)s),
                              days = screen_use_count.days + EXCLUDED.days
                """,
                {"today": today, "keep_days": keep_days, "most": MOST_COUNT},
            )
        if keep_months > 0:
            cr.execute(
                """
                DELETE FROM screen_use_count
                 WHERE span = 'month' AND day < (date_trunc('month', %s::date) - make_interval(months => %s))::date
                """,
                [today, keep_months],
            )
        cr.execute(
            """
            DELETE FROM screen_use_gesture g
             WHERE NOT EXISTS (SELECT 1 FROM screen_use_count c WHERE g.id IN (c.gesture_id, c.after_id))
            """
        )
        cr.execute(
            """
            DELETE FROM screen_use_profile p
             WHERE NOT EXISTS (SELECT 1 FROM screen_use_count c WHERE c.profile_id = p.id)
            """
        )
        self.env.invalidate_all()


class ScreenUseReport(models.Model):
    _name = "screen.use.report"
    _description = "Use of the screens"
    _auto = False
    _order = "day desc, count desc"

    span = fields.Selection([("day", "Day"), ("month", "Month")], "Counted by", readonly=True)
    day = fields.Date("Day", readonly=True)
    profile_id = fields.Many2one("screen.use.profile", "Profile", readonly=True)
    window = fields.Char("Window", readonly=True)
    screen = fields.Char("Screen", readonly=True)  # the window without its part
    kind = fields.Selection(
        [("method", "Method"), ("button", "Button"), ("action", "Window opened")], "Kind", readonly=True
    )
    gesture_id = fields.Many2one("screen.use.gesture", "Gesture", readonly=True)
    after_id = fields.Many2one("screen.use.gesture", "After", readonly=True)
    after_window = fields.Char("After, in the window", readonly=True)
    count = fields.Integer("Done", readonly=True)
    refused = fields.Integer("Refused", readonly=True)

    def init(self):
        self.env.cr.execute(
            """
            CREATE OR REPLACE VIEW screen_use_report AS
            SELECT c.id, c.span, c.day, c.profile_id, g.window, split_part(g.window, '/', 1) AS screen, g.kind,
                   c.gesture_id, c.after_id, a.window AS after_window, c.count, c.refused
              FROM screen_use_count c
              JOIN screen_use_gesture g ON g.id = c.gesture_id
              LEFT JOIN screen_use_gesture a ON a.id = c.after_id
            """
        )
