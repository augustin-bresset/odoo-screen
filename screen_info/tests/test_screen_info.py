from unittest.mock import patch

from odoo import release
from odoo.addons.screen_info import odoo_api
from odoo.addons.screen_info.models.screen_info import asked_of
from odoo.tests import TransactionCase, new_test_user, tagged

PARTNERS = {
    "screen": "base.action_partner_form",
    "record_type": "res.partner",
    "view": "form",
}
SETTINGS = """
<form>
    <app name="screen_info_probe" string="Probe">
        <block title="Pages">
            <setting string="Probe of pages" documentation="/applications/sales/crm/pipeline.html">
                <field name="display_name"/>
            </setting>
            <setting string="Probe of headings" documentation="/applications/sales/crm/pipeline.html#stages"/>
            <setting string="Elsewhere" documentation="https://elsewhere.example.com/page.html"/>
            <setting string="Out of it" documentation="/applications/../../login.html"/>
        </block>
    </app>
</form>
"""


@tagged("post_install", "-at_install")
class TestScreenInfo(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.worker = new_test_user(cls.env, login="info_worker", groups="base.group_user")
        cls.keeper = new_test_user(
            cls.env, login="info_keeper", groups="base.group_user,screen_info.group_info_technical"
        )
        cls.visitor = new_test_user(cls.env, login="info_visitor", groups="base.group_portal")
        cls.admin = cls.env.ref("base.user_admin")

    def about(self, user, **place):
        return self.env["screen.info"].with_user(user).with_context(lang=user.lang).about(place)

    def own(self, record, name):
        """`record` as a record of this module: Odoo says who made a record by its external identifier."""
        self.env["ir.model.data"].create(
            {"module": "screen_info", "name": name, "model": record._name, "res_id": record.id}
        )
        return record

    def window(self):
        """A window on the contacts with a description, a view of its own with a button, and a menu."""
        view = self.env["ir.ui.view"].create(
            {
                "name": "screen.info.probe.form",
                "model": "res.partner",
                "arch": """
                    <form>
                        <header>
                            <button name="open_commercial_entity" type="object" string="Make a company"
                                    help="Makes the company this person works for."/>
                            <button name="address_get" type="object" string="Addresses" title="Where they are"/>
                            <button name="get_import_templates" type="object" string="Hidden"
                                    groups="base.group_system" help="For the keepers only."/>
                        </header>
                        <field name="name"/>
                        <field name="ref" required="1"/>
                        <field name="email" readonly="type == 'contact'"/>
                        <field name="child_ids"><list><field name="email" required="type == 'invoice'"/></list></field>
                    </form>""",
            }
        )
        action = self.env["ir.actions.act_window"].create(
            {
                "name": "Probe of people",
                "res_model": "res.partner",
                "view_mode": "form",
                "view_id": view.id,
                "help": """<p class="o_view_nocontent_smiling_face">Add a person</p>
                    <p>Every person the company <b>works</b> with.<br/>One line each.</p>
                    <script>alert(1)</script>""",
            }
        )
        self.own(action, "action_probe_people")
        top = self.env["ir.ui.menu"].create({"name": "Probe of menus"})
        menu = self.env["ir.ui.menu"].create(
            {"name": "People", "parent_id": top.id, "action": f"ir.actions.act_window,{action.id}"}
        )
        self.own(menu, "menu_probe_people")
        return action, menu

    # --- A field ------------------------------------------------------------------

    def test_a_field_is_said_as_odoo_says_it(self):
        said = self.about(self.worker, **PARTNERS, element="field", field="type", label="Address Type")
        thing = said["thing"]
        self.assertEqual((thing["kind"], thing["type"]), ("field", "selection"))
        self.assertEqual(thing["label"], self.env["res.partner"].fields_get(["type"])["type"]["string"])
        self.assertIn("Contact", thing["choices"])
        self.assertFalse(thing.get("more_choices"))
        self.assertNotIn("required", thing)
        self.assertNotIn("technical", said)
        self.assertEqual(said["modules"][0]["title"], self.env.ref("base.module_base").shortdesc)
        self.assertNotIn("name", said["modules"][0])  # a technical name
        self.assertEqual(said["screen"]["name"], self.env.ref("base.action_partner_form").name)

        name = self.about(self.worker, **PARTNERS, element="field", field="name")["thing"]
        self.assertEqual(name["type"], "char")
        vat = self.about(self.worker, **PARTNERS, element="field", field="vat")["thing"]
        self.assertTrue(vat["help"])

    def test_where_the_value_of_a_field_comes_from(self):
        parent = self.about(self.worker, **PARTNERS, element="field", field="parent_id")["thing"]
        self.assertEqual(
            (parent["type"], parent["relation"]), ("many2one", odoo_api.model_name(self.env, "res.partner"))
        )
        children = self.about(self.worker, **PARTNERS, element="field", field="child_ids")["thing"]
        self.assertEqual(children["type"], "one2many")
        copied = self.about(self.worker, **PARTNERS, element="field", field="country_code")["thing"]
        strings = self.env["res.partner"].fields_get(["country_id"])["country_id"]["string"]
        self.assertEqual(copied["copied"][0], strings)
        self.assertEqual(len(copied["copied"]), 2)
        self.assertNotIn("computed", copied)
        computed = self.about(self.worker, **PARTNERS, element="field", field="complete_name")["thing"]
        self.assertTrue(computed["computed"])
        self.assertEqual(computed["readonly"], "always")

    def test_what_the_view_adds_about_a_field(self):
        action, _menu = self.window()
        place = {"screen": "screen_info.action_probe_people", "record_type": "res.partner", "view": "form"}
        ref = self.about(self.worker, **place, element="field", field="ref")["thing"]
        self.assertEqual(ref["required"], "always")
        email = self.about(self.worker, **place, element="field", field="email")["thing"]
        self.assertEqual(email["readonly"], "sometimes")
        self.assertNotIn("required", email)
        line = self.about(self.worker, **place, element="column", field="child_ids.email")["thing"]
        self.assertEqual(line["required"], "sometimes")
        # by the number of the action too, as the page says a window that has no external identifier
        place["screen"] = f"action-{action.id}"
        self.assertEqual(self.about(self.worker, **place, element="field", field="ref")["thing"]["required"], "always")

    def test_a_field_through_the_lists_of_a_form(self):
        said = self.about(self.keeper, **PARTNERS, element="column", field="child_ids.email")
        self.assertEqual(said["thing"]["label"], self.env["res.partner"].fields_get(["email"])["email"]["string"])
        self.assertEqual(said["technical"]["path"], "child_ids.email")
        self.assertEqual((said["technical"]["model"], said["technical"]["field"]), ("res.partner", "email"))
        deep = self.about(self.keeper, **PARTNERS, element="field", field="user_ids.company_id.name")
        self.assertEqual(deep["technical"]["model"], "res.company")
        # a step that is not a relation, a step that is not a field
        for path in ("name.email", "child_ids.nothing", "nothing.email"):
            self.assertNotIn("thing", self.about(self.worker, **PARTNERS, element="field", field=path), path)

    def test_a_hidden_field_is_not_there(self):
        field = self.env["res.partner"]._fields["vat"]
        self.patch(field, "groups", "base.group_system")
        self.env.invalidate_all()
        for user in (self.worker, self.keeper):
            said = self.about(user, **PARTNERS, element="field", field="vat", label="Tax ID")
            self.assertNotIn("thing", said)
            # nothing that tells the field exists: no module of its own, no name
            self.assertNotIn("field", said.get("technical", {}))
            self.assertEqual(said, self.about(user, **PARTNERS, element="field", field="no_such_field", label="Tax ID"))
        self.assertIn("thing", self.about(self.admin, **PARTNERS, element="field", field="vat"))

    def test_a_model_the_person_may_not_read(self):
        place = {"record_type": "ir.model.fields", "view": "form", "element": "field", "field": "name"}
        self.assertNotIn("thing", self.about(self.worker, **place))
        self.assertNotIn("modules", self.about(self.worker, **place))
        self.assertIn("thing", self.about(self.admin, **place))
        # through a relation too: a list of the users that holds records the person may not read
        as_worker = self.env(user=self.worker)
        fields = as_worker["res.users"].fields_get(None, ["relation"])
        closed = [
            name
            for name, facts in fields.items()
            if facts.get("relation") and not odoo_api.readable(as_worker, facts["relation"])
        ]
        self.assertTrue(closed, "no relation of res.users leads to a model a worker may not read")
        comodel = fields[closed[0]]["relation"]
        inside = next(name for name, field in self.env[comodel]._fields.items() if not field.groups)
        through = {**PARTNERS, "element": "field", "field": f"user_ids.{closed[0]}.{inside}"}
        self.assertNotIn("thing", self.about(self.worker, **through))
        self.assertIn("thing", self.about(self.admin, **through))

    # --- A button -----------------------------------------------------------------

    def test_a_button(self):
        self.window()
        place = {"screen": "screen_info.action_probe_people", "record_type": "res.partner", "view": "form"}
        said = self.about(self.keeper, **place, element="button", field="open_commercial_entity")
        self.assertEqual(said["thing"]["kind"], "button")
        self.assertEqual(said["thing"]["label"], "Make a company")
        self.assertEqual(said["thing"]["help"], "Makes the company this person works for.")
        self.assertEqual(said["modules"][0]["title"], self.env.ref("base.module_base").shortdesc)
        self.assertEqual(said["technical"]["method"], "open_commercial_entity")
        self.assertEqual(
            self.about(self.worker, **place, element="button", field="address_get")["thing"]["title"], "Where they are"
        )
        # a button the view keeps for others: its help is not read; a private method: nothing
        hidden = self.about(self.worker, **place, element="button", field="get_import_templates")
        self.assertNotIn("help", hidden.get("thing", {}))
        self.assertNotIn("thing", self.about(self.worker, **place, element="button", field="_compute_display_name"))
        self.assertNotIn("thing", self.about(self.worker, **place, element="button", field="no_such_method"))

    def test_a_button_that_opens_a_window(self):
        action, _menu = self.window()
        view = self.env["ir.ui.view"].create(
            {
                "name": "screen.info.probe.list",
                "model": "res.partner",
                "arch": f'<list><field name="name"/><button name="{action.id}" type="action" string="People"/></list>',
            }
        )
        opener = self.env["ir.actions.act_window"].create(
            {"name": "Probe of lists", "res_model": "res.partner", "view_mode": "list", "view_id": view.id}
        )
        place = {"screen": f"action-{opener.id}", "record_type": "res.partner", "view": "list"}
        said = self.about(self.keeper, **place, element="button", field=str(action.id))
        self.assertEqual(said["thing"]["opens"], "Probe of people")
        self.assertEqual(said["technical"]["action"], "screen_info.action_probe_people")
        self.assertEqual(said["modules"][0]["title"], "Screen information")
        # the number of an action that is on no button of the view says nothing
        other = self.env.ref("base.action_partner_form")
        self.assertNotIn("thing", self.about(self.keeper, **place, element="button", field=str(other.id)))

    # --- A window, a menu ---------------------------------------------------------

    def test_a_window_with_its_description_and_its_menu(self):
        self.window()
        place = {"screen": "screen_info.action_probe_people", "record_type": "res.partner", "view": "form"}
        said = self.about(self.keeper, **place, element="screen", label="Probe of people")
        screen = said["screen"]
        self.assertEqual(screen["name"], "Probe of people")
        self.assertEqual(screen["help"], "Add a person\nEvery person the company works with.\nOne line each.")
        self.assertEqual(screen["menu"], ["Probe of menus", "People"])
        self.assertEqual(screen["model"], odoo_api.model_name(self.env, "res.partner"))
        self.assertNotIn("thing", said)
        self.assertEqual(said["modules"][0]["title"], "Screen information")
        self.assertEqual(said["modules"][0]["author"], "augustin-bresset")
        self.assertEqual(said["technical"]["action"], "screen_info.action_probe_people")
        self.assertEqual(said["technical"]["modules"], ["screen_info"])
        self.assertTrue(said["docs"]["search"].endswith("/search.html?q=Probe%20of%20people"))
        # a tab, a zone: the window they are on, and their own label in the search
        tab = self.about(self.worker, **place, element="tab", field="pieces", label="Pieces & parts")
        self.assertEqual(tab["screen"]["name"], "Probe of people")
        self.assertTrue(tab["docs"]["search"].endswith("?q=Pieces%20%26%20parts"))

    def test_a_window_kept_for_others(self):
        action, _menu = self.window()
        action.group_ids = self.env.ref("base.group_system")
        place = {"screen": "screen_info.action_probe_people", "record_type": "res.partner", "view": "form"}
        self.assertNotIn("screen", self.about(self.worker, **place, element="screen"))
        self.assertIn("screen", self.about(self.admin, **place, element="screen"))
        # a window on records the person may not read
        closed = self.env["ir.actions.act_window"].create({"name": "Probe of fields", "res_model": "ir.model.fields"})
        rules = {"screen": f"action-{closed.id}", "record_type": "ir.model.fields", "view": "list", "element": "screen"}
        self.assertNotIn("screen", self.about(self.worker, **rules))
        self.assertIn("screen", self.about(self.admin, **rules))
        # in a window opened above the screen, the screen under it is not said
        above = self.about(self.admin, **place, element="field", field="name", dialog="Some window")
        self.assertNotIn("screen", above)
        self.assertIn("thing", above)

    def test_a_menu(self):
        _action, menu = self.window()
        said = self.about(self.keeper, element="menu", field="screen_info.menu_probe_people", label="People")
        self.assertEqual(said["thing"], {"kind": "menu", "label": "People", "path": ["Probe of menus", "People"]})
        self.assertEqual(said["screen"]["name"], "Probe of people")
        self.assertTrue(said["screen"]["opened_by_menu"])
        self.assertEqual(said["technical"]["menu"], "screen_info.menu_probe_people")
        # a menu the person does not see
        menu.group_ids = self.env.ref("base.group_system")
        self.env.transaction.invalidate_ormcache()
        hidden = self.about(self.keeper, element="menu", field="screen_info.menu_probe_people", label="People")
        self.assertNotIn("thing", hidden)
        self.assertNotIn("screen", hidden)
        # an identifier that is not a menu's
        self.assertNotIn("thing", self.about(self.keeper, element="menu", field="base.action_partner_form"))

    # --- The modules --------------------------------------------------------------

    def test_the_modules_say_themselves(self):
        base, info = odoo_api.modules_said(self.env, ["base", "screen_info", "no_such_module"])
        self.assertEqual(base["name"], "base")
        self.assertIsNone(base["website"])  # Odoo's own: its site is not a link to give
        self.assertEqual(info["title"], "Screen information")
        self.assertTrue(info["summary"])
        module = self.env["ir.module.module"].search([("name", "=", "screen_info")])
        module.write({"website": "https://example.org/screen", "author": "Someone"})
        self.assertEqual(odoo_api.modules_said(self.env, ["screen_info"])[0]["website"], "https://example.org/screen")
        module.website = "javascript:alert(1)"
        self.assertIsNone(odoo_api.modules_said(self.env, ["screen_info"])[0]["website"])
        self.assertEqual(odoo_api.field_modules(self.env, "res.partner", "name")[0], "base")

    # --- The documentation --------------------------------------------------------

    def test_the_addresses_of_the_documentation(self):
        self.assertEqual(odoo_api.doc_version(), "20.0")
        self.assertEqual(odoo_api.doc_base("en_US"), "https://www.odoo.com/documentation/20.0")
        self.assertEqual(odoo_api.doc_base("fr_FR"), "https://www.odoo.com/documentation/20.0/fr")
        self.assertEqual(odoo_api.doc_base("fr_BE"), "https://www.odoo.com/documentation/20.0/fr")
        self.assertEqual(odoo_api.doc_base("pt_BR"), "https://www.odoo.com/documentation/20.0/pt_BR")
        self.assertEqual(odoo_api.doc_base("pt_PT"), "https://www.odoo.com/documentation/20.0")
        self.assertEqual(odoo_api.doc_base("th_TH", "21.0"), "https://www.odoo.com/documentation/21.0/th")
        self.assertEqual(odoo_api.doc_base(False), "https://www.odoo.com/documentation/20.0")
        with patch.object(release, "version_info", (21, 0, 0, "alpha", 1, "")):
            self.assertEqual(odoo_api.doc_base("fr_FR"), "https://www.odoo.com/documentation/master/fr")
        with patch.object(release, "version_info", ("saas~20", 2, 0, "final", 0, "")):
            self.assertEqual(odoo_api.doc_version(), "saas-20.2")
        self.assertEqual(
            odoo_api.doc_search("https://www.odoo.com/documentation/20.0/fr", "Délai & prix / lot?"),
            "https://www.odoo.com/documentation/20.0/fr/search.html?q=D%C3%A9lai%20%26%20prix%20%2F%20lot%3F",
        )
        self.env["res.lang"]._activate_lang("fr_FR")
        self.worker.lang = "fr_FR"
        docs = self.about(
            self.worker.with_context(lang="fr_FR"), **PARTNERS, element="field", field="name", label="Nom"
        )["docs"]
        self.assertEqual(docs["base"], "https://www.odoo.com/documentation/20.0/fr")
        self.assertEqual(docs["language"], "fr")
        self.assertTrue(docs["search"].startswith("https://www.odoo.com/documentation/20.0/fr/search.html?q="))

    def test_a_page_is_a_path_inside_the_documentation(self):
        for good in ("/applications/sales/crm.html", "/applications/general/users/2fa.html#two-factor_setup.x"):
            self.assertEqual(odoo_api.doc_path(good), good)
        for bad in (
            "https://elsewhere.example.com/page.html",
            "//elsewhere.example.com/page.html",
            "/applications/../../login.html",
            "applications/sales/crm.html",
            "/applications/sales/crm",
            "/applications/sales/crm.html?next=//elsewhere.example.com",
            "/applications/sales/crm.html#a b",
            "/" + "a" * 300 + ".html",
            "",
            None,
        ):
            self.assertIsNone(odoo_api.doc_path(bad), bad)

    def test_where_most_pages_of_a_module_are(self):
        root = odoo_api.doc_root_of
        self.assertEqual(
            root(["/applications/sales/crm/pipeline.html", "/applications/sales/crm/x/y.html#z"]),
            "/applications/sales/crm",
        )
        mixed = [
            "/applications/general/users.html",
            "/applications/general/a/b.html",
            "/applications/websites/website/c.html",
        ]
        self.assertEqual(root(mixed), "/applications/general")
        self.assertIsNone(root(["/applications/sales/crm.html", "/developer/reference.html"]))
        self.assertIsNone(root([]))
        roots = odoo_api.doc_roots()
        self.assertEqual(roots["crm"], "/applications/sales/crm")
        self.assertEqual(roots["sale"], "/applications/sales/sales")
        Info = self.env["screen.info"]
        self.assertEqual(Info._doc_root("sale_management"), "/applications/sales/sales")  # of the module it extends
        self.assertEqual(Info._doc_root("base"), "/applications/general")
        self.assertIsNone(Info._doc_root("screen_info"))

    def test_the_pages_the_settings_point_to(self):
        view = self.env["ir.ui.view"].create(
            {"name": "screen.info.probe.settings", "model": "res.config.settings", "arch": SETTINGS}
        )
        self.own(view, "view_probe_settings")
        nobody = self.env["ir.ui.view"].create(
            {
                "name": "screen.info.probe.by_hand",
                "model": "res.config.settings",
                "arch": SETTINGS.replace("pipeline", "by_hand"),
            }
        )
        self.assertTrue(nobody)
        self.env.transaction.invalidate_ormcache("templates")
        Info = self.env["screen.info"]
        found = [page for page in Info._documented() if page[0] == "screen_info"]
        self.assertEqual(
            found,
            [
                ("screen_info", "/applications/sales/crm/pipeline.html", "Probe of pages", ("display_name",)),
                ("screen_info", "/applications/sales/crm/pipeline.html#stages", "Probe of headings", ()),
            ],
        )
        self.assertFalse([page for page in Info._documented() if "by_hand" in page[1]])  # a view nobody owns
        self.assertEqual(Info._doc_root("screen_info"), "/applications/sales/crm")
        # the field of a setting: its page, exactly
        settings = {"record_type": "res.config.settings", "view": "form", "element": "field", "field": "display_name"}
        docs = self.about(self.admin, **settings)["docs"]
        self.assertEqual(docs["exact"], [{"path": "/applications/sales/crm/pipeline.html", "label": "Probe of pages"}])
        # a thing of the module: the pages of its settings are given to be matched, and where they start
        self.window()
        docs = self.about(self.worker, screen="screen_info.action_probe_people", element="screen")["docs"]
        self.assertEqual(docs["root"], "/applications/sales/crm")
        self.assertEqual([page["label"] for page in docs["settings"]], ["Probe of pages", "Probe of headings"])
        self.assertNotIn("exact", docs)
        # kept until a view changes
        view.arch = SETTINGS.replace("Probe of pages", "Pages of the probe")
        self.assertIn("Pages of the probe", [page[2] for page in Info._documented()])

    # --- Who asks, and what ---------------------------------------------------------

    def test_what_does_not_look_right_is_dropped(self):
        self.assertEqual(asked_of(None), {})
        self.assertEqual(asked_of(["field"]), {})
        self.assertEqual(asked_of({"element": "everything", "field": "name"}), {})
        asked = asked_of(
            {
                "screen": "base.action'); drop table",
                "record_type": "res.partner; --",
                "view": "Form",
                "menu": "no_dot",
                "element": "field",
                "field": "name'); drop table",
                "label": "  Two\n words " + "L" * 500,
                "record": 7,
                "url": "/odoo/anything",
            }
        )
        self.assertEqual(set(asked), {"element", "label"})
        self.assertEqual(len(asked["label"]), 120)
        self.assertTrue(asked["label"].startswith("Two words L"))
        self.assertNotIn("field", asked_of({"element": "field", "field": ".".join(["child_ids"] * 7)}))
        self.assertNotIn("field", asked_of({"element": "field", "field": "a" * 201}))
        self.assertNotIn("field", asked_of({"element": "field", "field": 7}))
        self.assertNotIn("field", asked_of({"element": "button", "field": "child_ids.email"}))
        self.assertNotIn("field", asked_of({"element": "tab", "field": "pieces"}))
        self.assertEqual(asked_of({"element": "button", "field": "42"})["field"], "42")
        self.assertNotIn("record_type", asked_of({"record_type": "a" * 129}))
        # asked all the same, each gives the search and nothing more
        for place in ({}, None, "field", {"element": "field", "field": "name", "record_type": "no.such.model"}):
            said = self.env["screen.info"].with_user(self.worker).about(place)
            self.assertEqual(set(said), {"docs"}, place)
            self.assertEqual(set(said["docs"]), {"base", "language"}, place)

    def test_only_those_who_work_in_odoo_are_answered(self):
        place = {**PARTNERS, "element": "field", "field": "name", "label": "Name"}
        self.assertEqual(self.about(self.visitor, **place), {})
        self.assertEqual(self.about(self.env.ref("base.public_user"), **place), {})
        self.assertIn("thing", self.about(self.worker, **place))

    def test_the_technical_names_are_for_those_who_may_read_them(self):
        place = {**PARTNERS, "element": "field", "field": "country_code", "label": "Country Code"}
        self.assertNotIn("technical", self.about(self.worker, **place))
        names = self.about(self.keeper, **place)["technical"]
        self.assertEqual(names["model"], "res.partner")
        self.assertEqual(names["field"], "country_code")
        self.assertEqual(names["related"], "country_id.code")
        self.assertEqual(names["action"], "base.action_partner_form")
        self.assertEqual(names["modules"], ["base"])
        # in developer mode, anyone who works in Odoo reads them
        with patch.object(odoo_api, "in_debug", return_value=True):
            self.assertEqual(self.about(self.worker, **place)["technical"]["field"], "country_code")

    def test_no_value_of_a_record_is_ever_said(self):
        partner = self.env["res.partner"].create({"name": "VALUE-NEVER-SAID", "ref": "REF-NEVER-SAID"})
        said = self.about(self.keeper, **PARTNERS, record=partner.id, element="field", field="ref", label="Reference")
        self.assertNotIn("NEVER-SAID", repr(said))
