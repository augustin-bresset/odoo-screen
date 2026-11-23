from datetime import timedelta

from odoo import fields
from odoo.addons.screen_remark.odoo_api import set_param_int
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, new_test_user, tagged

PLACE = {
    "screen": "base.action_partner_form",
    "menu": "contacts.menu_contacts",
    "record_type": "res.partner",
    "record": 7,
    "view": "form",
    "element": "field",
    "field": "child_ids.email",
    "label": "Email",
    "url": "/odoo/action-base.action_partner_form/7",
}


@tagged("post_install", "-at_install")
class TestScreenRemark(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worker = new_test_user(cls.env, login="remark_worker", groups="base.group_user")
        cls.other = new_test_user(cls.env, login="remark_other", groups="base.group_user")
        cls.reader = new_test_user(
            cls.env, login="remark_reader", groups="base.group_user,screen_remark.group_remark_reader"
        )
        cls.Remark = cls.env["screen.remark"]

    def make(self, user, **vals):
        return self.Remark.with_user(user).create({**PLACE, **vals})

    def test_the_server_says_who_and_when(self):
        remark = self.make(
            self.worker,
            author_id=self.reader.id,
            state="done",
            kind="wrong",
            answer="forged",
            time="2020-01-01 00:00:00",
            text="  Two fields ask the same thing  ",
            blocking=1,
        )
        self.assertEqual(remark.author_id, self.worker)
        self.assertEqual((remark.state, remark.kind, remark.answer), ("received", False, False))
        self.assertGreater(remark.time, fields.Datetime.now() - timedelta(minutes=1))
        self.assertEqual(remark.text, "Two fields ask the same thing")
        self.assertTrue(remark.blocking)
        self.assertIn("base.group_user", remark.roles.split("\n"))
        self.assertEqual(remark.place, "res.partner / form / child_ids.email")

    def test_what_does_not_pass_is_dropped(self):
        remark = self.make(
            self.worker,
            field="x'); drop table",
            view="spreadsheet",
            element="everything",
            record="12",
            label="L" * 500,
            url="https://elsewhere.example.com/",
        )
        self.assertFalse(remark.field)
        self.assertFalse(remark.view)
        self.assertFalse(remark.element)
        self.assertFalse(remark.record)
        self.assertEqual(len(remark.label), 120)
        self.assertFalse(remark.url)
        self.assertFalse(self.make(self.worker, url="//elsewhere.example.com/x").url)
        self.assertEqual(self.make(self.worker).record_type, "res.partner")

    def test_what_is_around_is_kept(self):
        remark = self.make(
            self.worker,
            element="tab",
            field="pieces",
            label="Pieces",
            within="zone:workshop.queue,tab:pieces,field:line_ids",
            within_label="  Queue of lots \u203a  Pieces ",
        )
        self.assertEqual(remark.element, "tab")
        self.assertEqual(remark.within, "zone:workshop.queue,tab:pieces,field:line_ids")
        self.assertEqual(remark.within_label, "Queue of lots \u203a Pieces")
        self.assertEqual(self.Remark.with_user(self.worker).mine()[0]["within_label"], "Queue of lots \u203a Pieces")
        dropped = self.make(self.worker, within="tab:<script>", within_label="W" * 500)
        self.assertFalse(dropped.within)
        self.assertEqual(len(dropped.within_label), 200)

    def test_a_thing_without_a_name_is_placed_by_what_is_around_it(self):
        bare = {"screen": "suite.action_workshop", "record_type": False, "view": "client", "element": "button"}
        in_zone = self.make(self.worker, **bare, field=False, label="Take the next", within="zone:workshop.queue")
        self.assertEqual(in_zone.place, "suite.action_workshop / client / zone:workshop.queue / Take the next")
        alone = self.make(self.worker, **bare, field=False, label="Weigh")
        self.assertEqual(alone.place, "suite.action_workshop / client / Weigh")
        # a name says the place by itself: what is around it is not repeated
        named = self.make(self.worker, within="tab:contacts,field:child_ids")
        self.assertEqual(named.place, "res.partner / form / child_ids.email")

    def test_a_remark_without_a_word_is_a_remark(self):
        remark = self.make(self.worker, text="", blocking=False)
        self.assertFalse(remark.text)
        self.assertFalse(remark.blocking)

    def test_a_minute_holds_so_many_remarks(self):
        set_param_int(self.env, "screen_remark.per_minute", 3)
        for _ in range(3):
            self.make(self.worker)
        with self.assertRaises(UserError):
            self.make(self.worker)
        self.make(self.other)  # the limit is per person

    def test_an_author_reads_only_their_own(self):
        mine = self.make(self.worker)
        theirs = self.make(self.other)
        seen = self.Remark.with_user(self.worker).search([])
        self.assertIn(mine, seen)
        self.assertNotIn(theirs, seen)

    def test_nobody_rewrites_or_deletes_a_remark(self):
        remark = self.make(self.worker)
        for user in (self.worker, self.reader):
            with self.assertRaises(AccessError):
                remark.with_user(user).write({"text": "changed"})
            with self.assertRaises(AccessError):
                remark.with_user(user).unlink()

    def test_those_who_answer_read_all_and_move_them_on(self):
        first = self.make(self.worker)
        second = self.make(self.other)
        found = self.Remark.with_user(self.reader).search([])
        self.assertIn(first, found)
        self.assertIn(second, found)

        first.with_user(self.reader).action_seen(kind="unclear")
        self.assertEqual((first.state, first.kind, first.seen_by), ("seen", "unclear", self.reader))
        self.assertTrue(first.seen_at)

        first.with_user(self.reader).action_done(answer="  The field is renamed.  ", kind="wrong")
        self.assertEqual((first.state, first.kind, first.answer), ("done", "wrong", "The field is renamed."))
        self.assertEqual(first.done_by, self.reader)
        self.assertFalse(first.answer_read)

        with self.assertRaises(AccessError):
            second.with_user(self.worker).action_seen()
        with self.assertRaises(UserError):
            second.with_user(self.reader).action_seen(kind="nonsense")

    def test_dealt_with_unseen_is_seen_too(self):
        remark = self.make(self.worker)
        remark.with_user(self.reader).action_done(answer="Done.")
        self.assertEqual(remark.seen_by, self.reader)
        self.assertEqual(remark.seen_at, remark.done_at)

    def test_the_author_reads_the_answer(self):
        remark = self.make(self.worker)
        Remark = self.Remark.with_user(self.worker)
        self.assertEqual(Remark.unread_count(), 0)
        remark.with_user(self.reader).action_done(answer="Fixed.")
        self.assertEqual(Remark.unread_count(), 1)
        listed = Remark.mine()
        self.assertEqual(listed[0]["answer"], "Fixed.")
        self.assertEqual(listed[0]["model_name"], "Contact")
        with self.assertRaises(AccessError):
            remark.with_user(self.reader).action_read()
        remark.with_user(self.worker).action_read()
        self.assertEqual(Remark.unread_count(), 0)
        self.assertEqual(self.Remark.with_user(self.other).mine(), [])

    def test_the_answer_dialog(self):
        remark = self.make(self.worker)
        action = remark.with_user(self.reader).action_answer()
        wizard = (
            self.env["screen.remark.answer"]
            .with_user(self.reader)
            .with_context(action["context"])
            .create({"kind": "missing", "answer": "Added to the form."})
        )
        wizard.action_done()
        self.assertEqual((remark.state, remark.kind, remark.answer), ("done", "missing", "Added to the form."))
        with self.assertRaises(AccessError):
            remark.with_user(self.worker).action_answer()

    def test_old_remarks_dealt_with_are_forgotten(self):
        old = self.make(self.worker)
        recent = self.make(self.worker)
        waiting = self.make(self.worker)
        (old | recent).with_user(self.reader).action_done(answer="ok")
        old.sudo().write({"done_at": fields.Datetime.now() - timedelta(days=400)})
        self.assertEqual(self.Remark._purge_done(), 1)
        self.assertFalse(old.exists())
        self.assertTrue(recent.exists() and waiting.exists())
        set_param_int(self.env, "screen_remark.keep_done_days", 0)
        recent.sudo().write({"done_at": fields.Datetime.now() - timedelta(days=4000)})
        self.assertEqual(self.Remark._purge_done(), 0)

    def test_the_screens_of_those_who_answer(self):
        action = self.env.ref("screen_remark.action_screen_remark")
        self.assertEqual(action.res_model, "screen.remark")
        menu = self.env.ref("screen_remark.menu_screen_remark_root")
        Menus = self.env["ir.ui.menu"]
        self.assertIn(menu.id, Menus.with_user(self.reader).load_menus(debug=False))
        self.assertNotIn(menu.id, Menus.with_user(self.worker).load_menus(debug=False))
        for view in ("list", "form", "kanban", "search"):
            self.env["screen.remark"].with_user(self.reader).get_views([(False, view)])

    def test_a_field_without_a_label_is_named_as_odoo_names_it(self):
        remark = self.make(self.worker, label=False, field="child_ids.email")
        self.assertEqual(remark.label, "Email")
        self.assertEqual(self.make(self.worker, label=False, field="name").label, "Name")
        self.assertFalse(self.make(self.worker, label=False, field="nothing.here").label)
        in_dialog = self.make(self.worker, label=False, field="name", dialog="Split the lot")
        self.assertFalse(in_dialog.label)  # the fields of a dialog are not the screen's
