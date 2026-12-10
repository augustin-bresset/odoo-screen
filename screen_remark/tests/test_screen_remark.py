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
        self.assertFalse(self.make(self.worker, url="/\t/evil.example/x").url)
        # what a browser would read as another site: it drops a tab or a line break, and takes a backslash for
        # a slash (asked of the check itself: a minute holds only so many remarks)
        for elsewhere in (
            "https://elsewhere.example.com/",
            "//elsewhere.example.com/x",
            "/\t/evil.example/x",
            "/\n/evil.example",
            "/\r/evil.example",
            " //evil.example",
            " /odoo/action-1",
            "/odoo/action-1\n",
            "/\\evil.example",
            "\\\\evil.example",
            "/odoo/action 1",
            "/odoo/\x00action-1",
            "/odoo/\x7faction-1",
            "javascript:alert(1)",
            "",
        ):
            self.assertNotIn("url", self.Remark._what_was_sent({"url": elsewhere}), repr(elsewhere))
        for inside in (
            "/",
            "/odoo/action-base.action_partner_form/7",
            "/odoo/contacts/7?debug=1&view_type=form",
            "/web#action=12&model=res.partner&view_type=list",
            "/odoo/action-12/new?name=A%20B%2Fc",
            "/odoo/r\u00e9glages",
        ):
            self.assertEqual(self.Remark._what_was_sent({"url": inside}).get("url"), inside)
        inside = "/odoo/contacts/7?debug=1&view_type=form#top"
        self.assertEqual(self.make(self.worker, url=inside).url, inside)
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

    def test_where_the_click_was_is_kept_as_a_share_of_the_thing(self):
        remark = self.make(self.worker, at_x=0.25, at_y=0.6666)
        self.assertEqual((remark.at_x, remark.at_y), (0.25, 0.667))
        self.assertEqual(remark.place, "res.partner / form / child_ids.email")  # the click is not the place
        for wrong in (1.5, -0.1, True, "0.5"):
            self.assertFalse(self.make(self.worker, at_x=wrong).at_x, wrong)
        self.assertEqual(self.make(self.worker, at_x=1, at_y=0).at_x, 1)

    def test_an_area_keeps_its_corners_and_what_it_holds(self):
        names = ",".join(f"field:line_ids.column_{n}" for n in range(20))  # longer than one name may be
        remark = self.make(self.worker, at_x=0, at_y=0, to_x=0.5, to_y=1, covers=names, covers_label=" Email,  Phone ")
        self.assertEqual(
            (remark.to_x, remark.to_y, remark.covers, remark.covers_label), (0.5, 1, names, "Email, Phone")
        )
        spot = remark._spot()
        self.assertEqual([spot[m] for m in ("at_x", "at_y", "to_x", "to_y")], [0, 0, 0.5, 1])
        mine = self.Remark.with_user(self.worker).mine()[0]
        self.assertEqual((mine["covers_label"], mine["to_x"]), ("Email, Phone", 0.5))
        dropped = self.make(self.worker, to_x=2, covers="field:<script>")
        self.assertFalse(dropped.to_x)
        self.assertFalse(dropped.covers)
        self.assertNotIn("to_x", dropped._spot())

    def test_what_the_screen_showed_is_kept_and_given_back(self):
        state = '{"pdp": {"tab": "labor", "model": 12, "margin": null}}'
        words = " Model R123 \u203a  Labor "
        remark = self.make(self.worker, url="/odoo/action-1", screen_context=words, screen_state=state)
        self.assertEqual(remark.screen_context, "Model R123 \u203a Labor")
        self.assertEqual(remark.screen_state, '{"pdp":{"margin":null,"model":12,"tab":"labor"}}')
        spot = remark._spot()
        self.assertEqual(spot["screen_state"]["pdp"]["model"], 12)
        self.assertEqual(spot["screen_context"], "Model R123 \u203a Labor")
        self.assertEqual(self.Remark.with_user(self.worker).mine()[0]["screen_context"], "Model R123 \u203a Labor")

    def test_a_state_holds_ids_flags_and_names_only(self):
        for state in (
            "not json",
            "[1]",
            "{}",
            '{"pdp": 1}',
            '{"pdp": {"typed": "a price of 1 200"}}',
            '{"pdp": {"weight": 1.5}}',
            '{"pdp": {"lines": [1]}}',
            '{"pdp": {"tab": "' + "x" * 65 + '"}}',
            '{"pdp": {"tab": "' + "x" * 2000 + '"}}',
        ):
            self.assertFalse(self.make(self.worker, screen_state=state).screen_state, state)

    def test_go_there_shows_the_thing_on_its_screen(self):
        remark = self.make(self.worker, at_x=0.25, at_y=0.5, within="tab:contacts,field:child_ids")
        action = remark.with_user(self.reader).action_go()
        self.assertEqual((action["type"], action["tag"]), ("ir.actions.client", "screen_remark.go"))
        spot = action["params"]
        self.assertEqual(spot["url"], PLACE["url"])
        self.assertEqual((spot["element"], spot["field"], spot["label"]), ("field", "child_ids.email", "Email"))
        self.assertEqual(spot["within"], "tab:contacts,field:child_ids")
        self.assertEqual((spot["at_x"], spot["at_y"]), (0.25, 0.5))
        self.assertEqual(self.Remark.with_user(self.worker).mine()[0]["spot"], spot)
        # a remark made before the click was kept: no point, the thing only
        self.assertNotIn("at_x", self.make(self.worker)._spot())
        with self.assertRaises(UserError):
            self.make(self.worker, url=False).with_user(self.reader).action_go()
        # a row written before an address was checked this way: "Go there" does not follow it
        old = self.make(self.worker)
        old.sudo().write({"url": "/\t/evil.example/x"})
        self.assertFalse(old._spot()["url"])
        mine = {r["id"]: r for r in self.Remark.with_user(self.worker).mine()}
        self.assertFalse(mine[old.id]["url"])
        with self.assertRaises(UserError):
            old.with_user(self.reader).action_go()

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

    def test_answer_without_closing_keeps_the_remark_open(self):
        remark = self.make(self.worker)
        remark.with_user(self.reader).action_done(answer="Which one?", closed=False)
        self.assertEqual(remark.state, "seen")
        self.assertEqual(remark.answer, "Which one?")
        self.assertFalse(remark.done_at)
        remark.with_user(self.reader).action_done(answer="Thanks.")
        self.assertEqual(remark.state, "done")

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

    def test_two_remarks_at_one_place_share_it_whatever_their_language(self):
        english = self.make(self.worker, label="Email")
        french = self.make(self.other, label="Courriel")
        self.assertTrue(english.place_id)
        self.assertEqual(english.place_id, french.place_id)
        self.assertEqual(english.place_id.key, english.place)
        # the whole screen is said by its names, not by its title as each author read it
        bare = {"element": "screen", "field": False}
        lots = self.make(self.worker, **bare, label="Contacts")
        contacts = self.make(self.other, **bare, label="Carnet d'adresses")
        self.assertEqual(lots.place_id, contacts.place_id)
        self.assertEqual(lots.place, "res.partner / form")
        elsewhere = self.make(self.worker, field="name", label="Name")
        self.assertNotEqual(elsewhere.place_id, english.place_id)

    def test_a_place_is_named_in_the_language_of_its_reader(self):
        self.env["res.lang"]._activate_lang("fr_FR")
        self.env["ir.module.module"]._load_module_terms(["base"], ["fr_FR"])
        place = self.make(self.worker, label="Email").place_id
        name = place.with_user(self.reader).with_context(lang="en_US").display_name
        contacts = self.env["res.partner"].fields_get(["child_ids"], ["string"])["child_ids"]["string"]
        self.assertEqual(name, f"Contact (Form) \u203a {contacts} \u203a Email")  # the path, then the field
        french = place.with_user(self.reader).with_context(lang="fr_FR").display_name
        model = self.env["ir.model"].with_context(lang="fr_FR")._get("res.partner").name
        self.assertTrue(french.startswith(f"{model} (Formulaire) \u203a "), french)
        self.assertNotEqual(french, name)
        # the field is said as Odoo says it to the reader, whatever its author read
        again = self.make(self.other, label="Courriel").place_id.with_context(lang="en_US")
        self.assertEqual(again.display_name, name)

    def test_a_screen_drawn_by_a_suite_is_named_by_its_action(self):
        action = self.env["ir.actions.client"].create({"name": "Workshop", "tag": "suite_workshop"})
        by_tag = {"record_type": False, "view": "client", "field": False, "element": "button", "label": "Weigh"}
        self.assertEqual(
            self.make(self.worker, **by_tag, screen="suite_workshop").place_id.display_name, "Workshop \u203a Weigh"
        )
        by_number = self.make(self.worker, **by_tag, screen=f"action-{action.id}")
        self.assertEqual(by_number.place_id.display_name, "Workshop \u203a Weigh")
        whole = self.make(self.worker, **{**by_tag, "element": "screen", "label": "Atelier"}, screen="suite_workshop")
        self.assertEqual(whole.place_id.display_name, "Workshop")
        partners = self.env.ref("base.action_partner_form")
        by_id = self.make(self.worker, **by_tag, screen="base.action_partner_form", within_label="Queue")
        self.assertEqual(by_id.place_id.display_name, f"{partners.name} \u203a Queue \u203a Weigh")

    def test_a_screen_that_cannot_be_found_is_named_by_its_names(self):
        gone = {"view": "client", "field": False, "element": "button", "label": "Weigh"}
        cases = {
            "pdp_frontend.action_pdp_frontend_workspace": "pdp_frontend.action_pdp_frontend_workspace \u203a Weigh",
            "action-999999": "action-999999 \u203a Weigh",
            "base.res_partner_1": "base.res_partner_1 \u203a Weigh",  # not an action
        }
        for screen, name in cases.items():
            self.assertEqual(
                self.make(self.worker, **gone, screen=screen, record_type=False).place_id.display_name, name
            )
        uninstalled = self.make(self.worker, screen=False, record_type="pdp.lot", field="weight", label="Weight")
        self.assertEqual(uninstalled.place_id.display_name, "pdp.lot \u203a Weight")
        bare = self.make(self.worker, screen=False, record_type=False, view=False, field=False, label=False)
        self.assertFalse(bare.place_id)

    def test_an_author_without_the_role_still_makes_a_remark(self):
        remark = self.make(self.worker, field="phone", label="Phone")
        self.assertTrue(remark.place_id)
        self.assertEqual(self.Remark.with_user(self.worker).mine()[0]["id"], remark.id)
        Places = self.env["screen.remark.place"]
        with self.assertRaises(AccessError):
            Places.with_user(self.worker).search([])
        for user in (self.worker, self.reader):
            with self.assertRaises(AccessError):
                remark.place_id.with_user(user).write({"key": "changed"})
            with self.assertRaises(AccessError):
                Places.with_user(user).create({"key": "made by hand"})
        self.assertIn(remark.place_id, Places.with_user(self.reader).search([]))

    def test_a_place_is_found_by_what_its_name_says(self):
        email = self.make(self.worker, label="Email")
        weigh = self.make(
            self.worker, screen="suite_workshop", record_type=False, view="client", field=False, label="Weigh"
        )
        Remarks = self.Remark.with_user(self.reader)
        self.assertIn(email, Remarks.search([("place_id", "ilike", "child_ids")]))
        self.assertIn(weigh, Remarks.search([("place_id", "ilike", "weigh")]))
        self.assertNotIn(email, Remarks.search([("place_id", "ilike", "weigh")]))
        self.assertIn(
            self.make(self.worker, field="phone", label=False), Remarks.search([("place_id", "ilike", "Contact")])
        )

    def test_a_place_no_remark_points_at_is_forgotten(self):
        old = self.make(self.worker, field="phone", label="Phone")
        kept = self.make(self.worker)
        place = old.place_id
        old.with_user(self.reader).action_done(answer="ok")
        old.sudo().write({"done_at": fields.Datetime.now() - timedelta(days=400)})
        self.assertEqual(self.Remark._purge_done(), 1)
        self.assertFalse(place.exists())
        self.assertTrue(kept.place_id.exists())

    def test_the_remarks_made_before_there_were_places_get_theirs(self):
        first = self.make(self.worker, element="screen", field=False, label="Contacts")
        second = self.make(self.other, element="screen", field=False, label="Carnet d'adresses")
        # as an older rule left them: the title in the place, and no place yet
        for remark in first | second:
            self.env.cr.execute(
                "UPDATE screen_remark SET place = %s, place_id = NULL WHERE id = %s",
                [f"res.partner / form / {remark.label}", remark.id],
            )
        self.env["screen.remark.place"].sudo().search([("remark_ids", "=", False)]).unlink()
        self.env.invalidate_all()
        self.Remark._place_all()
        self.assertEqual((first.place, second.place), ("res.partner / form", "res.partner / form"))
        self.assertTrue(first.place_id)
        self.assertEqual(first.place_id, second.place_id)
        self.assertEqual(first.place_id.label, "Contacts")  # the oldest remark's

    def sent_to(self, user):
        return [m for u, kind, m in self.sent if u == user and kind == "screen_remark/unseen"]

    def capture(self):
        """Keep the messages sent to the web client of the users, instead of the bus."""
        self.sent = []
        self.patch(
            type(self.env["res.users"]),
            "_bus_send",
            lambda users, kind, message, *a, **k: self.sent.append((users, kind, message)),
        )

    def test_those_who_answer_count_the_remarks_not_seen(self):
        self.assertIsNone(self.Remark.with_user(self.worker).unseen_count())
        before = self.Remark.with_user(self.reader).unseen_count()
        first, second = self.make(self.worker), self.make(self.other)
        self.assertEqual(self.Remark.with_user(self.reader).unseen_count(), before + 2)
        first.with_user(self.reader).action_seen()
        self.assertEqual(self.Remark.with_user(self.reader).unseen_count(), before + 1)
        second.with_user(self.reader).action_done(answer="ok")
        self.assertEqual(self.Remark.with_user(self.reader).unseen_count(), before)

    def test_a_new_remark_is_told_to_those_who_answer_but_not_to_its_author(self):
        self.capture()
        remark = self.make(self.worker, text="Two fields ask the same thing " + "x" * 100)
        told = self.sent_to(self.reader)
        self.assertEqual(len(told), 1)
        self.assertEqual(told[0]["count"], self.Remark.with_user(self.reader).unseen_count())
        (notice,) = told[0]["remarks"]
        self.assertEqual(notice["id"], remark.id)
        self.assertEqual(notice["author"], self.worker.name)
        self.assertEqual(notice["label"], "Email")
        self.assertTrue(notice["text"].startswith("Two fields"))
        self.assertLessEqual(len(notice["text"]), 81)
        self.assertEqual(self.sent_to(self.worker), [])
        self.assertEqual(self.sent_to(self.other), [])

    def test_the_author_who_answers_gets_the_count_but_no_notice(self):
        self.capture()
        self.make(self.reader)
        (told,) = self.sent_to(self.reader)
        self.assertEqual(told["remarks"], [])

    def test_the_count_is_sent_again_when_a_remark_is_seen_or_answered(self):
        remark = self.make(self.worker)
        self.capture()
        remark.with_user(self.reader).action_seen()
        remark.with_user(self.reader).action_done(answer="ok")
        counts = [m["count"] for m in self.sent_to(self.reader)]
        self.assertEqual(len(counts), 2)
        self.assertEqual(counts[0], counts[1])
        self.assertTrue(all(not m["remarks"] for m in self.sent_to(self.reader)))

    # --- The values shown then ------------------------------------------------

    def test_the_values_shown_are_kept_cleaned_and_cut(self):
        said = "Open: Merged\n  Barcode:   TRI26069 \n\n  Qty: 1\x00\n"
        remark = self.make(self.worker, screen_values=said)
        self.assertEqual(remark.screen_values, "Open: Merged\n  Barcode: TRI26069\n  Qty: 1")
        self.assertEqual(self.Remark.with_user(self.worker).mine()[0]["screen_values"], remark.screen_values)
        long = self.make(self.worker, screen_values="\n".join("x" * 500 for _ in range(200))).screen_values
        self.assertLessEqual(len(long), 4000)
        self.assertLessEqual(max(map(len, long.split("\n"))), 200)
        self.assertFalse(self.make(self.worker, screen_values=12).screen_values)
        with self.assertRaises(AccessError):
            remark.with_user(self.other).read(["screen_values"])

    # --- The types of remarks -------------------------------------------------

    def test_those_who_answer_make_the_list_of_types(self):
        Kind = self.env["screen.remark.kind"]
        with self.assertRaises(AccessError):
            Kind.with_user(self.worker).create({"name": "Slow"})
        slow = Kind.with_user(self.reader).create({"name": "Too slow"})
        self.assertEqual(slow.code, "too_slow")
        self.assertNotEqual(Kind.with_user(self.reader).create({"name": "Too slow"}).code, "too_slow")
        remark = self.make(self.worker)
        remark.with_user(self.reader).action_seen(kind="too_slow")
        slow.with_user(self.reader).name = "Slow screen"
        self.assertEqual(remark.kind, "too_slow")
        self.assertEqual(dict(self.Remark.fields_get(["kind"])["kind"]["selection"])["too_slow"], "Slow screen")
        with self.assertRaises(UserError):
            slow.with_user(self.reader).unlink()
        with self.assertRaises(UserError):
            slow.with_user(self.reader).code = "other"
        slow.with_user(self.reader).active = False
        answer = self.env["screen.remark.answer"].with_user(self.reader)
        self.assertNotIn("too_slow", dict(answer.fields_get(["kind"])["kind"]["selection"]))
        self.assertEqual(remark.kind, "too_slow")
        self.assertFalse(remark.with_user(self.reader).action_answer()["context"]["default_kind"])
