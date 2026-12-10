"""A remark: someone pointed at a place of a screen and said something about it.

What the page sends is where it was pointed and what the author said;
who, when and with which groups is set here, from the session. Nobody
writes a remark through the ORM: the author creates it, and the role that
reads remarks moves it on through `action_seen` and `action_done`, which
stamp who and when.
"""

import json
import re
import uuid
from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError

from ..odoo_api import (
    bus_send,
    field_string,
    group_xmlids,
    model_name,
    param_int,
    recompute,
    signed_in,
    users_with_group,
)
from .screen_remark_place import MEMBERS

# What the page may send. Everything else is set here, or dropped.
SENT = (
    "blocking",
    "text",
    "screen",
    "menu",
    "record_type",
    "record",
    "view",
    "element",
    "field",
    "label",
    "dialog",
    "within",
    "within_label",
    "at_x",
    "at_y",
    "to_x",
    "to_y",
    "covers",
    "covers_label",
    "screen_context",
    "screen_state",
    "screen_values",
    "url",
)
NAMES = ("screen", "menu", "record_type", "field", "within")  # identifiers of Odoo, or paths of them
NAME = re.compile(r"^[A-Za-z0-9_.,:-]{1,200}$")
VIEWS = {
    "form",
    "list",
    "kanban",
    "calendar",
    "pivot",
    "graph",
    "activity",
    "map",
    "gantt",
    "cohort",
    "hierarchy",
    "client",
}
# where in the thing it was clicked, or where an area drawn in it begins and ends, as fractions of its
# width and of its height
AT = ("at_x", "at_y", "to_x", "to_y")
COVERS = re.compile(r"^[A-Za-z0-9_.,:-]{1,1000}$")  # the names of what an area holds
# an address inside Odoo: a path, with no second slash or backslash after the first (a browser reads
# both as another site), and no space or control character (a browser drops a tab or a line break:
# "/\t/site" becomes "//site")
ADDRESS = re.compile(r"/(?![/\\])[^\\\x00-\x20\x7f]*")
# what a screen declares to be shown again: ids, flags and names, never what is typed or read on it
STATE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
MAX_STATE = 1000
# the values the page showed, as lines of text: how many, how long each, how long in all
MAX_VALUE_LINES = 80
MAX_VALUE_LINE = 200
MAX_VALUES = 4000
CUT = {
    "text": 2000,
    "label": 120,
    "dialog": 120,
    "within_label": 200,
    "covers_label": 500,
    "screen_context": 300,
    "url": 500,
}
ELEMENTS = [
    ("field", "Field"),
    ("button", "Button"),
    ("column", "Column"),
    ("tab", "Tab"),
    ("menu", "Menu"),
    ("zone", "Zone"),
    ("screen", "Screen"),
]
STATES = [("received", "Received"), ("seen", "Seen"), ("done", "Done")]
READER = "screen_remark.group_remark_reader"
UNSEEN = "screen_remark/unseen"  # the message of the bus: how many remarks wait, and the new ones
EXCERPT = 80  # characters of what was said, in the notice of a new remark


def place_of(values):
    """The place of a remark (a remark, or the values of one), by names: they do not change with the
    author's language, and remarks made at one place in different languages share it.

    A thing without a name is said by what is around it, then by its label;
    the whole screen by the screen's names alone, as its label is its title as
    the author read it (in a dialog, the title is all that tells one dialog
    from another).
    """
    label = values["label"]
    if values["element"] == "screen" and not values["dialog"]:
        label = None
    thing = [values["field"]] if values["field"] else [values["within"], label]
    parts = [values["record_type"] or values["screen"], values["view"], *thing]
    return " / ".join(p for p in parts if p)


def address_of(value):
    """The address of a screen when it is inside Odoo; None for anything else."""
    return value if isinstance(value, str) and ADDRESS.fullmatch(value) else None


def state_of(value):
    """The state a screen declared, `{screen: {member: id, flag or name}}`, written the same way whatever
    its order; None when it is anything else."""
    if not isinstance(value, str) or len(value) > MAX_STATE:
        return None
    try:
        state = json.loads(value)
    except ValueError:
        return None

    def named(text):
        return isinstance(text, str) and bool(STATE_NAME.match(text))

    def plain(member):
        return member is None or isinstance(member, int) or named(member)  # a flag is an int too

    fits = (
        isinstance(state, dict)
        and bool(state)
        and all(
            named(screen) and isinstance(members, dict) and all(named(n) and plain(m) for n, m in members.items())
            for screen, members in state.items()
        )
    )
    return json.dumps(state, sort_keys=True, separators=(",", ":")) if fits else None


def values_of(value):
    """The lines of the values a screen showed, cleaned and cut, their indent kept; None when there is none."""
    if not isinstance(value, str):
        return None
    lines = []
    for line in value[: 2 * MAX_VALUES].split("\n")[:MAX_VALUE_LINES]:
        words = " ".join("".join(c for c in line if c.isprintable() or c.isspace()).split())
        if words:
            lines.append(("  " if line.startswith("  ") else "") + words[:MAX_VALUE_LINE])
    return "\n".join(lines)[:MAX_VALUES] or None


class ScreenRemarkKind(models.Model):
    """The types a remark is given by those who answer; they make their own list."""

    _name = "screen.remark.kind"
    _description = "Type of remark"
    _order = "sequence, id"

    name = fields.Char("Name", required=True, translate=True)
    # what remarks keep: it does not change when the type is renamed or translated
    code = fields.Char("Code", readonly=True, copy=False)
    sequence = fields.Integer("Sequence", default=10)
    active = fields.Boolean("Offered", default=True)

    _code_unique = models.Constraint("unique(code)", "Two types of remark have the same code.")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("code"):
                said = re.sub(r"[^a-z0-9]+", "_", str(vals.get("name", "")).lower()).strip("_")[:30]
                taken = said and self.with_context(active_test=False).search_count([("code", "=", said)])
                vals["code"] = said if said and not taken else f"{said or 'type'}_{uuid.uuid4().hex[:8]}"
        return super().create(vals_list)

    def write(self, vals):
        if "code" in vals:
            raise UserError(_("The code of a type of remark does not change."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _keep_the_used_ones(self):
        used = self.env["screen.remark"].sudo().search_count([("kind", "in", self.mapped("code"))], limit=1)
        if used:
            raise UserError(_("Remarks have this type: stop offering it instead of deleting it."))

    @api.model
    def _choices(self, offered=False):
        """`(code, name)` of every type, or of those offered only."""
        every = self.sudo().with_context(active_test=offered)
        return [(kind.code, kind.name) for kind in every.search([])]


class ScreenRemark(models.Model):
    _name = "screen.remark"
    _description = "Remark on a screen"
    _order = "time desc, id desc"
    _rec_name = "label"

    author_id = fields.Many2one("res.users", "Author", required=True, readonly=True, index=True, ondelete="restrict")
    time = fields.Datetime("Sent", required=True, readonly=True, index=True)
    roles = fields.Text("Groups of the author", readonly=True)
    blocking = fields.Boolean("It stops them from working", readonly=True)
    text = fields.Text("What they said", readonly=True)

    screen = fields.Char("Screen", readonly=True)
    menu = fields.Char("Menu", readonly=True)
    record_type = fields.Char("Kind of record", readonly=True)
    record = fields.Integer("Record", readonly=True)
    view = fields.Char("View", readonly=True)
    element = fields.Selection(ELEMENTS, "Pointed at", readonly=True)
    field = fields.Char("Field, column or button", readonly=True)
    label = fields.Char("Label", readonly=True)
    dialog = fields.Char("Dialog", readonly=True)
    # What is around the thing pointed at, outermost first: `tab:pieces,field:line_ids`, and as the author read it.
    within = fields.Char("Inside (names)", readonly=True)
    within_label = fields.Char("Inside", readonly=True)
    # where in the thing the click was, from its left and its top: 0.5 is the middle (empty: not kept)
    at_x = fields.Float("Clicked across", digits=(4, 3), readonly=True)
    at_y = fields.Float("Clicked down", digits=(4, 3), readonly=True)
    # an area drawn instead of a click: where it ends (`at_x`, `at_y` where it begins), and what it holds
    to_x = fields.Float("Area to, across", digits=(4, 3), readonly=True)
    to_y = fields.Float("Area to, down", digits=(4, 3), readonly=True)
    covers = fields.Char("In the area (names)", readonly=True)
    covers_label = fields.Char("In the area", readonly=True)
    # what the screen said it showed (a record it loaded, a tab, a line), and what shows it again
    screen_context = fields.Char("The screen showed", readonly=True)
    screen_state = fields.Char("State of the screen", readonly=True)
    url = fields.Char("Address", readonly=True)
    # the fields the page showed when it was pointed at, as text: for the author and those who answer
    screen_values = fields.Text("Values shown then", readonly=True)
    # The place by names, the key remarks are found together by; `place_id` says it to the reader.
    place = fields.Char("Place (names)", compute="_compute_place", store=True, index=True)
    place_id = fields.Many2one("screen.remark.place", "Place", readonly=True, index=True, ondelete="restrict")
    stops = fields.Integer("Stop their author", compute="_compute_stops", store=True, aggregator="sum")

    state = fields.Selection(STATES, "State", required=True, default="received", readonly=True, index=True)
    kind = fields.Selection("_kind_choices", "Kind", readonly=True)
    seen_by = fields.Many2one("res.users", "Seen by", readonly=True, ondelete="set null")
    seen_at = fields.Datetime("Seen on", readonly=True)
    done_by = fields.Many2one("res.users", "Dealt with by", readonly=True, ondelete="set null")
    done_at = fields.Datetime("Dealt with on", readonly=True)
    answer = fields.Text("Answer", readonly=True)
    answer_read = fields.Boolean("Answer read", readonly=True)

    @api.model
    def _kind_choices(self):
        return self.env["screen.remark.kind"]._choices()  # all of them: an old remark keeps its type

    @api.depends("record_type", "view", "field", "screen", "label", "within", "element", "dialog")
    def _compute_place(self):
        for remark in self:
            remark.place = place_of(remark)

    @api.depends("blocking")
    def _compute_stops(self):
        for remark in self:
            remark.stops = 1 if remark.blocking else 0

    # --- Making a remark ------------------------------------------------------

    @api.model
    def _what_was_sent(self, vals):
        """The members the page may send, checked and cut; a member that does not pass is dropped."""
        kept = {}
        for key in SENT:
            value = vals.get(key)
            if value in (None, False, ""):
                continue
            if key == "blocking":
                kept[key] = bool(value)
            elif key == "record":
                if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                    kept[key] = value
            elif key == "view":
                if value in VIEWS:
                    kept[key] = value
            elif key == "element":
                if value in dict(ELEMENTS):
                    kept[key] = value
            elif key in AT:
                if isinstance(value, (int, float)) and not isinstance(value, bool) and 0 <= value <= 1:
                    kept[key] = round(float(value), 3)
            elif key in NAMES:
                if isinstance(value, str) and NAME.match(value):
                    kept[key] = value
            elif key == "screen_values":
                values = values_of(value)
                if values:
                    kept[key] = values
            elif key == "screen_state":
                state = state_of(value)
                if state:
                    kept[key] = state
            elif key == "covers":
                if isinstance(value, str) and COVERS.match(value):
                    kept[key] = value
            elif key == "url":
                # an address inside Odoo only: "Go there" must never lead elsewhere
                if address_of(value):
                    kept[key] = value[: CUT[key]]
            elif isinstance(value, str):
                text = value.strip() if key == "text" else " ".join(value.split())
                if text:
                    kept[key] = text[: CUT[key]]
        return kept

    @api.model
    def _with_label(self, kept):
        """A field or column the page found no label for is named as Odoo names it, in the author's language."""
        if kept.get("label") or kept.get("element") not in ("field", "column") or kept.get("dialog"):
            return kept
        label = field_string(self.env, kept.get("record_type"), kept.get("field"))
        return {**kept, "label": label[: CUT["label"]]} if label else kept

    @api.model_create_multi
    def create(self, vals_list):
        user = self.env.user
        if not signed_in(user):
            raise AccessError(_("Sign in to make a remark."))
        limit = param_int(self.env, "screen_remark.per_minute", 20)
        since = fields.Datetime.now() - timedelta(minutes=1)
        sent = self.sudo().search_count([("author_id", "=", user.id), ("time", ">=", since)])
        if limit and sent + len(vals_list) > limit:
            raise UserError(_("Too many remarks in a minute. Wait a little, then send it again."))
        groups = group_xmlids(user)
        now = fields.Datetime.now()
        made = [
            {
                **self._with_label(self._what_was_sent(vals)),
                "author_id": user.id,
                "time": now,
                "roles": "\n".join(groups),
                "state": "received",
            }
            for vals in vals_list
        ]
        # the place, made with the first remark there: its author has no right on places
        described = [{**{m: v.get(m) for m in MEMBERS}, "key": place_of(_Members(v))} for v in made]
        for vals, place in zip(made, self.env["screen.remark.place"].sudo()._for(described), strict=True):
            vals["place_id"] = place.id
        remarks = super().create(made)
        remarks._tell_readers(notices=True)
        return remarks

    @api.model
    def _place_all(self):
        """Every remark at its place: the place said again by today's rule, then the places made.

        For the remarks made before there were places, or before the rule of
        `place` changed: the members of a place are those of the oldest remark
        made there.
        """
        remarks = self.sudo().search([], order="time, id")
        recompute(remarks, "place")
        described = [{**{m: r[m] for m in MEMBERS}, "key": r.place} for r in remarks]
        places = self.env["screen.remark.place"].sudo()._for(described)
        for remark, place in zip(remarks, places, strict=True):
            if remark.place_id != place:
                remark.place_id = place
        self.env["screen.remark.place"].sudo().search([("remark_ids", "=", False)]).unlink()

    # --- What happens to it ---------------------------------------------------

    def _check_reader(self):
        if not self.env.user.has_group(READER):
            raise AccessError(_("Only those who answer remarks can do this."))

    @api.model
    def unseen_count(self):
        """How many remarks no one has seen yet (received), for those who answer; None for anyone else."""
        if not self.env.user.has_group(READER):
            return None
        return self.sudo().search_count([("state", "=", "received")])

    def _notice(self):
        """What the notice of a new remark says: who, where, and the first words."""
        self.ensure_one()
        text = " ".join((self.text or "").split())
        if len(text) > EXCERPT:
            text = text[:EXCERPT].rstrip() + "…"
        return {
            "id": self.id,
            "author": self.author_id.name,
            "label": self.label or self.screen or "",
            "text": text,
        }

    def _tell_readers(self, notices=False):
        """Tell the signed-in people who answer, through the bus, how many remarks wait; with `notices`, that
        these remarks are new (their own author is not told about them)."""
        count = self.sudo().search_count([("state", "=", "received")])
        for user in users_with_group(self.env, READER):
            new = [r._notice() for r in self.sudo() if notices and r.author_id != user]
            bus_send(user, UNSEEN, {"count": count, "remarks": new})

    @api.model
    def _kind(self, kind):
        if kind in (None, False, ""):
            return None
        if kind not in dict(self._kind_choices()):
            raise UserError(_("Unknown kind of remark: %s", kind))
        return kind

    def action_seen(self, kind=None):
        """Mark as seen, by whoever answers; the kind may be given now."""
        self._check_reader()
        kind = self._kind(kind)
        now, user = fields.Datetime.now(), self.env.user
        for remark in self.sudo():
            values = {"kind": kind} if kind else {}
            if remark.state == "received":
                values.update(state="seen", seen_by=user.id, seen_at=now)
            if values:
                remark.write(values)
        self._tell_readers()
        return True

    def action_done(self, answer=None, kind=None, closed=True):
        """Dealt with, with an answer the author will read; seen at the same time if it was not.
        Not `closed`, the answer is given but the remark stays open (seen), as when a question is asked back."""
        self._check_reader()
        kind = self._kind(kind)
        answer = (answer or "").strip()[:2000] or False
        now, user = fields.Datetime.now(), self.env.user
        for remark in self.sudo():
            values = {"answer": answer, "answer_read": False}
            if closed:
                values.update(state="done", done_by=user.id, done_at=now)
            elif remark.state == "received":
                values["state"] = "seen"
            if kind:
                values["kind"] = kind
            if remark.state == "received":
                values.update(seen_by=user.id, seen_at=now)
            remark.write(values)
        self._tell_readers()
        return True

    def action_read(self):
        """The author has read the answers of these remarks."""
        if any(remark.author_id != self.env.user for remark in self.sudo()):
            raise AccessError(_("Only the author of a remark marks its answer as read."))
        self.sudo().filtered("answer").write({"answer_read": True})
        return True

    @api.model
    def _offered(self, kind):
        """The type, if it is still offered."""
        return kind if kind in dict(self.env["screen.remark.kind"]._choices(offered=True)) else False

    def action_answer(self):
        """Open the answer, to give the kind and say what is done."""
        self._check_reader()
        return {
            "type": "ir.actions.act_window",
            "res_model": "screen.remark.answer",
            "view_mode": "form",
            "target": "new",
            "context": {"default_remark_ids": self.ids, "default_kind": self._offered(self[:1].kind)},
        }

    def _spot(self):
        """What the page needs to show where the remark points: the address, and the thing by its names."""
        self.ensure_one()
        spot = {m: self[m] or False for m in ("element", "field", "label", "within", "within_label", "dialog")}
        # checked again: a row written before the rule of an address changed may hold one that leads elsewhere
        spot["url"] = address_of(self.url) or False
        if self.screen_state:
            spot.update(screen_state=json.loads(self.screen_state), screen_context=self.screen_context or False)
        # an empty fraction reads 0: both at 0 is a remark made before the click was kept
        if self.at_x or self.at_y or self.to_x or self.to_y:
            spot.update(at_x=self.at_x, at_y=self.at_y)
        if self.to_x or self.to_y:
            spot.update(to_x=self.to_x, to_y=self.to_y)
        return spot

    def action_go(self):
        """Open the screen the remark was made on, the thing pointed at shown on it."""
        self.ensure_one()
        if not address_of(self.url):
            raise UserError(_("This remark does not say the address of its screen."))
        return {"type": "ir.actions.client", "tag": "screen_remark.go", "params": self._spot()}

    # --- What the page asks ---------------------------------------------------

    @api.model
    def mine(self, limit=50):
        """The remarks of the person signed in, newest first, as "My remarks" shows them."""
        found = self.search([("author_id", "=", self.env.user.id)], limit=limit)
        return [
            {
                "id": r.id,
                "time": fields.Datetime.to_string(r.time),
                "element": r.element,
                "label": r.label,
                "record_type": r.record_type,
                "model_name": model_name(self.env, r.record_type) or False,
                "dialog": r.dialog,
                "within_label": r.within_label,
                "covers_label": r.covers_label,
                "screen_context": r.screen_context,
                "screen_values": r.screen_values,
                "to_x": r.to_x,
                "to_y": r.to_y,
                "screen": r.screen,
                "record": r.record or False,
                "url": address_of(r.url) or False,
                "spot": r._spot(),
                "text": r.text,
                "blocking": r.blocking,
                "state": r.state,
                "answer": r.answer,
                "answer_read": r.answer_read,
            }
            for r in found
        ]

    @api.model
    def unread_count(self):
        return self.search_count(
            [("author_id", "=", self.env.user.id), ("answer", "!=", False), ("answer_read", "=", False)]
        )

    # --- Forgetting -----------------------------------------------------------

    @api.model
    def _purge_done(self):
        days = param_int(self.env, "screen_remark.keep_done_days", 365)
        if days <= 0:
            return 0
        old = self.sudo().search(
            [("state", "=", "done"), ("done_at", "<", fields.Datetime.now() - timedelta(days=days))]
        )
        count = len(old)
        old.unlink()
        # a place no remark points at any more is forgotten with its last remark
        self.env["screen.remark.place"].sudo().search([("remark_ids", "=", False)]).unlink()
        return count


class _Members(dict):
    """The values of a remark about to be made, a member not sent being empty, as on a remark."""

    def __missing__(self, key):
        return False


class ScreenRemarkAnswer(models.TransientModel):
    _name = "screen.remark.answer"
    _description = "Answer to remarks"

    remark_ids = fields.Many2many("screen.remark", string="Remarks")
    kind = fields.Selection("_kind_choices", "Kind")
    answer = fields.Text("Answer", help="The author reads it in My remarks.")
    closed = fields.Boolean("Closed", default=True, help="Untick when the answer is a question: the remark stays open.")

    @api.model
    def _kind_choices(self):
        return self.env["screen.remark.kind"]._choices(offered=True)

    def action_seen(self):
        self.remark_ids.action_seen(self.kind)
        return {"type": "ir.actions.act_window_close"}

    def action_done(self):
        self.remark_ids.action_done(self.answer, self.kind, self.closed)
        return {"type": "ir.actions.act_window_close"}
