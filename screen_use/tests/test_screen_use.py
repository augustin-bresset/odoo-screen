import json
from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.addons.screen_use.models.screen_use import MOST_ADDED, MOST_COUNT
from odoo.addons.screen_use.odoo_api import declared_gestures, set_param
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

SCAN = {"kind": "method", "model": "res.partner", "name": "name_search"}
LOAD = {"kind": "method", "model": "res.partner", "name": "default_get"}
WINDOW = "base.action_partner_form"
DECLARED = {"name_search": WINDOW, "default_get": WINDOW + "/new"}
TABLES = ["screen_use_count", "screen_use_gesture", "screen_use_profile"]


class Declared:
    """res.partner declares two gestures, as a module of a suite would on its own model."""

    def declare(self):
        partner = type(self.env["res.partner"])
        partner._screen_use = DECLARED
        self.addCleanup(lambda: delattr(partner, "_screen_use"))
        set_param(self.env, "screen_use.enabled", True)


@tagged("post_install", "-at_install")
class TestScreenUse(Declared, TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worker = new_test_user(cls.env, login="use_worker", groups="base.group_user")
        cls.colleague = new_test_user(cls.env, login="use_colleague", groups="base.group_user")
        cls.manager = new_test_user(cls.env, login="use_manager", groups="base.group_user,base.group_partner_manager")
        cls.Count = cls.env["screen.use.count"]

    def setUp(self):
        super().setUp()
        self.declare()

    def note(self, user, *sent):
        return self.Count._note(user, list(sent))

    def rows(self):
        return {
            (c.gesture_id.name, c.after_id.name or None): (c.count, c.refused)
            for c in self.Count.search([("span", "=", "day")])
        }

    def test_what_the_modules_declare_is_read_with_its_window(self):
        declared = declared_gestures(self.env)
        self.assertEqual(declared[("res.partner", "name_search")], WINDOW)
        self.assertEqual(declared[("res.partner", "default_get")], WINDOW + "/new")
        settings = self.Count._page_settings()
        self.assertIn("res.partner.name_search", settings["gestures"])
        self.assertEqual(settings["pause"], 30)

    def test_nothing_is_counted_until_it_is_enabled(self):
        set_param(self.env, "screen_use.enabled", False)
        self.assertEqual(self.Count._page_settings(), {"enabled": False})
        self.assertEqual(self.note(self.worker, {**SCAN, "count": 3}), 0)
        self.assertFalse(self.Count.search([]))

    def test_a_gesture_is_counted_under_its_window_after_the_one_before(self):
        self.note(self.worker, {**LOAD, "count": 1}, {**SCAN, "after": LOAD, "count": 4, "refused": 1})
        self.assertEqual(self.rows(), {("default_get", None): (1, 0), ("name_search", "default_get"): (4, 1)})
        gesture = self.env["screen.use.gesture"].search([("name", "=", "name_search")])
        self.assertEqual((gesture.window, gesture.kind, gesture.model), (WINDOW, "method", "res.partner"))

    def test_counts_add_up_in_the_row_of_the_day(self):
        self.note(self.worker, {**SCAN, "count": 2})
        self.note(self.colleague, {**SCAN, "count": 5, "refused": 2})
        count = self.Count.search([])
        self.assertEqual(len(count), 1)  # two people of one profile: one row
        self.assertEqual((count.count, count.refused, count.days, count.span), (7, 2, 1, "day"))
        self.assertEqual(count.day, fields.Date.context_today(self.Count))

    def test_people_are_counted_by_the_groups_they_hold_and_never_named(self):
        self.note(self.worker, {**SCAN, "count": 1})
        self.note(self.manager, {**SCAN, "count": 1})
        profiles = self.Count.search([]).mapped("profile_id")
        self.assertEqual(len(profiles), 2)
        self.assertIn("base.group_partner_manager", " ".join(profiles.mapped("groups")))
        for model in ("screen.use.count", "screen.use.profile", "screen.use.gesture"):
            stored = [
                name
                for name, field in self.env[model]._fields.items()
                if getattr(field, "comodel_name", None) == "res.users"
            ]
            self.assertEqual(stored, [], model)
            # neither who wrote a row, nor when
            self.assertFalse({"create_uid", "create_date", "write_uid", "write_date"} & set(self.env[model]._fields))

    def test_only_who_works_in_odoo_is_counted(self):
        portal = new_test_user(self.env, login="use_portal", groups="base.group_portal")
        self.assertEqual(self.note(portal, {**SCAN, "count": 3}), 0)
        self.assertEqual(self.note(self.env.ref("base.public_user"), {**SCAN, "count": 3}), 0)
        self.assertFalse(self.Count.search([]))
        self.assertFalse(self.env["screen.use.profile"].search([]))

    def test_a_page_adds_no_more_than_a_ceiling_at_once(self):
        added = self.note(
            self.worker,
            {**SCAN, "count": 10000},
            {**LOAD, "count": 10000},
            {**SCAN, "after": LOAD, "count": 9000, "refused": 4000},  # cut where the ceiling is reached
            {**LOAD, "after": SCAN, "count": 5},  # past it: dropped
        )
        self.assertEqual(added, 3)
        rows = self.rows()
        self.assertEqual(
            rows,
            {
                ("name_search", None): (10000, 0),
                ("default_get", None): (10000, 0),
                ("name_search", "default_get"): (9000, 1000),
            },
        )
        self.assertEqual(sum(count + refused for count, refused in rows.values()), MOST_ADDED)

    def test_a_count_stops_at_what_its_column_holds(self):
        self.note(self.worker, {**SCAN, "count": 1})
        self.env.cr.execute("UPDATE screen_use_count SET count = %s, refused = %s", [MOST_COUNT - 3, MOST_COUNT])
        self.Count.invalidate_model()
        self.assertEqual(self.note(self.worker, {**SCAN, "count": 5, "refused": 1}, {**LOAD, "count": 2}), 2)
        self.assertEqual(self.rows(), {("name_search", None): (MOST_COUNT, MOST_COUNT), ("default_get", None): (2, 0)})
        # the row is full, and what comes after is still counted
        self.assertEqual(self.note(self.worker, {**SCAN, "count": 1}, {**LOAD, "count": 1}), 2)
        self.assertEqual(self.rows(), {("name_search", None): (MOST_COUNT, MOST_COUNT), ("default_get", None): (3, 0)})

    def test_the_counts_are_read_by_window_and_by_what_came_before(self):
        self.note(self.worker, {**LOAD, "count": 1}, {**SCAN, "after": LOAD, "count": 4, "refused": 1})
        admin = new_test_user(self.env, login="use_reader", groups="base.group_user,screen_use.group_use_reader")
        Report = self.env["screen.use.report"].with_user(admin)
        line = Report.search([("after_id", "!=", False)])
        self.assertEqual(
            (line.window, line.screen, line.after_window, line.kind, line.count, line.refused),
            (WINDOW, WINDOW, WINDOW + "/new", "method", 4, 1),
        )
        by_screen = Report.formatted_read_group([], ["screen"], ["count:sum", "refused:sum"])
        self.assertEqual([(g["screen"], g["count:sum"], g["refused:sum"]) for g in by_screen], [(WINDOW, 5, 1)])
        self.assertIn("Role / User", line.profile_id.name)  # the groups given by hand, as Odoo names them
        menu = self.env.ref("screen_use.menu_screen_use_root")
        self.assertIn(menu.id, self.env["ir.ui.menu"].with_user(admin)._visible_menu_ids())
        self.assertNotIn(menu.id, self.env["ir.ui.menu"].with_user(self.worker)._visible_menu_ids())
        # an administrator does not read them either, until the group is given
        settings = new_test_user(self.env, login="use_settings", groups="base.group_system")
        self.assertNotIn(menu.id, self.env["ir.ui.menu"].with_user(settings)._visible_menu_ids())
        from odoo.exceptions import AccessError

        with self.assertRaises(AccessError):
            self.env["screen.use.report"].with_user(settings).search([]).mapped("count")

        with self.assertRaises(AccessError):
            self.env["screen.use.report"].with_user(self.worker).search([]).mapped("count")

    def test_a_method_not_declared_is_not_counted(self):
        self.note(self.worker, {"kind": "method", "model": "res.partner", "name": "search_read", "count": 9})
        self.note(self.worker, {"kind": "method", "model": "no.such.model", "name": "scan", "count": 9})
        self.assertFalse(self.Count.search([]))

    def test_a_button_and_a_window_of_odoo_are_counted_without_declaring(self):
        self.note(
            self.worker,
            {"kind": "button", "model": "res.partner", "name": "action_archive", "count": 1},
            {"kind": "action", "name": WINDOW, "count": 2},
        )
        found = {(g.kind, g.window, g.model, g.name) for g in self.env["screen.use.gesture"].search([])}
        self.assertEqual(
            found,
            {
                ("button", "res.partner", "res.partner", "action_archive"),
                ("action", WINDOW, "ir.actions.actions", WINDOW),
            },
        )

    def test_a_page_is_not_believed_on_what_exists(self):
        self.note(
            self.worker,
            {"kind": "button", "model": "res.partner", "name": "_private", "count": 1},
            {"kind": "button", "model": "res.partner", "name": "no_such_button", "count": 1},
            {"kind": "action", "name": "base.no_such_action", "count": 1},
            {"kind": "action", "name": "base.model_res_partner", "count": 1},  # an identifier, not of an action
            {"kind": "other", "model": "res.partner", "name": "name_search", "count": 1},
            {**SCAN, "name": "name_search; DROP TABLE x", "count": 1},
            {**SCAN, "count": "many"},
            {**SCAN, "count": -4},
            {**SCAN, "count": True},
            "not a row",
        )
        self.assertFalse(self.Count.search([]))
        self.note(self.worker, {**SCAN, "count": 10**9})
        self.assertEqual(self.Count.search([]).count, 10000)
        self.assertEqual(self.note(self.worker, "not a list"), 0)

    def test_a_gesture_follows_its_window_when_the_module_moves_it(self):
        self.note(self.worker, {**SCAN, "count": 1})
        type(self.env["res.partner"])._screen_use = {"name_search": "base.elsewhere"}
        self.note(self.worker, {**SCAN, "count": 1})
        gesture = self.env["screen.use.gesture"].search([("name", "=", "name_search")])
        self.assertEqual((len(gesture), gesture.window), (1, "base.elsewhere"))
        self.assertEqual(self.Count.search([]).count, 2)

    def old(self, day, count, refused=0, after=None):
        self.note(self.worker, {**SCAN, "count": count, "refused": refused, **({"after": after} if after else {})})
        row = self.Count.search([("span", "=", "day"), ("day", "=", fields.Date.context_today(self.Count))])
        row = row.filtered(lambda r: bool(r.after_id) == bool(after))
        self.env.cr.execute("UPDATE screen_use_count SET day = %s WHERE id = %s", [day, row.id])
        self.Count.invalidate_model()

    def test_old_days_are_summed_by_month_and_the_totals_kept(self):
        today = fields.Date.context_today(self.Count)
        first = (today - timedelta(days=400)).replace(day=1)
        self.old(first, 3, 1)
        self.old(first + timedelta(days=4), 5)
        self.old(first + timedelta(days=4), 2, after=LOAD)
        self.old(today - timedelta(days=2), 7)
        self.Count._sum_old()
        months = self.Count.search([("span", "=", "month")])
        self.assertEqual(
            {(m.day, m.after_id.name or None): (m.count, m.refused, m.days) for m in months},
            {(first, None): (8, 1, 2), (first, "default_get"): (2, 0, 1)},
        )
        recent = self.Count.search([("span", "=", "day")])
        self.assertEqual((recent.day, recent.count), (today - timedelta(days=2), 7))
        self.Count._sum_old()  # again: nothing is summed twice
        self.assertEqual(sum(self.Count.search([("span", "=", "month")]).mapped("count")), 10)

    def test_the_sum_of_a_month_stops_at_what_its_column_holds(self):
        first = (fields.Date.context_today(self.Count) - timedelta(days=400)).replace(day=1)
        self.old(first, 3)
        self.old(first + timedelta(days=4), 5)
        self.env.cr.execute("UPDATE screen_use_count SET count = %s", [MOST_COUNT - 1])
        self.Count.invalidate_model()
        self.Count._sum_old()
        month = self.Count.search([])
        self.assertEqual((month.span, month.count, month.days), ("month", MOST_COUNT, 2))
        self.old(first + timedelta(days=9), 7)  # a day of that month handed over late: added to the full row
        self.Count._sum_old()
        month = self.Count.search([])
        self.assertEqual((month.span, month.count, month.days), ("month", MOST_COUNT, 3))

    def test_a_month_is_summed_only_once_it_is_whole(self):
        today = fields.Date.context_today(self.Count)
        set_param(self.env, "screen_use.keep_days", 1)
        self.old(today.replace(day=1), 4)  # this month: not over
        self.Count._sum_old()
        self.assertEqual(self.Count.search([]).span, "day")

    def test_months_and_what_nothing_counts_any_more_are_forgotten(self):
        today = fields.Date.context_today(self.Count)
        self.old((today - timedelta(days=800)).replace(day=1), 3)
        set_param(self.env, "screen_use.keep_months", 12)
        self.Count._sum_old()
        self.assertFalse(self.Count.search([]))
        self.assertFalse(self.env["screen.use.gesture"].search([]))
        self.assertFalse(self.env["screen.use.profile"].search([]))

    def test_only_those_given_the_group_read_the_counts(self):
        self.note(self.worker, {**SCAN, "count": 1})
        from odoo.exceptions import AccessError

        with self.assertRaises(AccessError):
            self.Count.with_user(self.worker).search([]).mapped("count")
        admin = new_test_user(self.env, login="use_admin", groups="base.group_user,screen_use.group_use_reader")
        self.assertEqual(self.Count.with_user(admin).search([]).count, 1)
        with self.assertRaises(AccessError):
            self.Count.with_user(admin).search([]).write({"count": 99})


@tagged("post_install", "-at_install")
class TestScreenUsePage(Declared, HttpCase):
    def setUp(self):
        super().setUp()
        self.declare()
        new_test_user(self.env, login="use_page", groups="base.group_user")
        self.authenticate("use_page", "use_page")

    def ask(self, url, **params):
        answer = self.url_open(
            url,
            data=json.dumps({"jsonrpc": "2.0", "method": "call", "params": params}),
            headers={"Content-Type": "application/json"},
        )
        return answer.json()

    def test_the_page_is_told_what_to_count(self):
        settings = self.ask("/screen_use/gestures")["result"]
        self.assertTrue(settings["enabled"])
        self.assertIn("res.partner.name_search", settings["gestures"])

    def test_the_page_hands_its_counts_over(self):
        self.assertTrue(self.ask("/screen_use/note", counts=[{**SCAN, "count": 2}])["result"])
        count = self.env["screen.use.count"].search([])
        self.assertEqual((count.gesture_id.window, count.count), (WINDOW, 2))

    def test_what_the_page_hands_over_is_kept_without_who_nor_when(self):
        # as a person signed in, through the address the page uses: what is really written
        counts = [{**LOAD, "count": 1}, {**SCAN, "after": LOAD, "count": 2}]
        self.assertTrue(self.ask("/screen_use/note", counts=counts)["result"])
        for model in ("screen.use.count", "screen.use.gesture", "screen.use.profile"):
            self.assertTrue(self.env[model].search([]), model)
        self.env.cr.execute(
            """
            SELECT table_name, column_name
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = ANY(%s)
               AND column_name = ANY(%s)
            """,
            [TABLES, ["create_uid", "create_date", "write_uid", "write_date"]],
        )
        self.assertEqual(self.env.cr.fetchall(), [])
        self.env.cr.execute(
            """
            SELECT table_name, column_name
              FROM information_schema.columns
             WHERE table_schema = current_schema()
               AND table_name = ANY(%s)
               AND (data_type LIKE 'timestamp%%' OR data_type LIKE 'time %%')
            """,
            [TABLES],
        )
        self.assertEqual(self.env.cr.fetchall(), [])  # no instant finer than the day

    def test_someone_of_the_portal_is_not_counted_nor_told_what_to_count(self):
        new_test_user(self.env, login="use_portal", groups="base.group_portal")
        self.authenticate("use_portal", "use_portal")
        self.assertEqual(self.ask("/screen_use/gestures")["result"], {"enabled": False})
        answer = self.ask("/screen_use/note", counts=[{**SCAN, "count": 2}])
        self.assertTrue(answer["result"])  # never an error for the page
        self.assertFalse(self.env["screen.use.count"].search([]))
        self.assertFalse(self.env["screen.use.profile"].search([]))
        self.assertFalse(self.env["screen.use.gesture"].search([]))

    def test_a_fault_of_the_module_is_never_an_error_for_the_page(self):
        with (
            patch.object(type(self.env["screen.use.count"]), "_note", side_effect=RuntimeError("broken")),
            self.assertLogs("odoo.addons.screen_use.controllers.main", level="WARNING"),
        ):
            answer = self.ask("/screen_use/note", counts=[{**SCAN, "count": 2}])
        self.assertTrue(answer["result"])
        self.assertNotIn("error", answer)

    def test_nobody_hands_counts_over_without_signing_in(self):
        self.logout()
        answer = self.ask("/screen_use/note", counts=[{**SCAN, "count": 2}])
        self.assertIn("error", answer)
        self.assertFalse(self.env["screen.use.count"].search([]))
