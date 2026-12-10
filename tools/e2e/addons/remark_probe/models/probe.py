from odoo import fields, models


class RemarkProbe(models.Model):
    _name = "remark.probe"
    _description = "Lot"
    # For the tests of screen_use: reading a lot is a gesture of the window of the lots.
    _screen_use = {"web_read": "remark_probe.action_probe/lot"}

    name = fields.Char("Lot", required=True)
    weight = fields.Float("Weight", help="What the lot weighs, in grams.")  # a help, for screen_info
    note = fields.Text("Note")
    state = fields.Selection([("draft", "Draft"), ("confirmed", "Confirmed")], default="draft")
    line_ids = fields.One2many("remark.probe.line", "probe_id", "Pieces")
    secret = fields.Char("Secret code")
    origin = fields.Char("Origin", readonly=True)  # shown read-only: its label points at no element of the page

    def action_confirm(self):
        self.write({"state": "confirmed"})

    def action_open_lines(self):
        return {"type": "ir.actions.act_window", "res_model": "remark.probe.line", "view_mode": "list"}

    def action_split(self):
        return {
            "type": "ir.actions.act_window",
            "name": "Split the lot",
            "res_model": "remark.probe.split",
            "view_mode": "form",
            "target": "new",
            "context": {"default_probe_id": self.id},
        }


class RemarkProbeLine(models.Model):
    _name = "remark.probe.line"
    _description = "Piece"

    probe_id = fields.Many2one("remark.probe", required=True, ondelete="cascade")
    label = fields.Char("Piece")
    amount = fields.Float("Amount")


class RemarkProbeSplit(models.TransientModel):
    _name = "remark.probe.split"
    _description = "Split the lot"

    probe_id = fields.Many2one("remark.probe")
    parts = fields.Integer("Parts", default=2)

    def action_apply(self):
        self.probe_id.note = f"split in {self.parts}"
