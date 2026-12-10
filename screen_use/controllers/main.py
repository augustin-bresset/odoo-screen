"""What the page asks of the module: what to count, and where to hand its counts over."""

import logging

import psycopg2
from odoo import http
from odoo.http import request

from ..odoo_api import is_internal

_logger = logging.getLogger(__name__)


class ScreenUse(http.Controller):
    @http.route("/screen_use/gestures", type="jsonrpc", auth="user", readonly=True)
    def gestures(self):
        """Whether the page counts, and which methods are gestures. Nothing for who does not work in Odoo."""
        if not is_internal(request.env.user):
            return {"enabled": False}
        return request.env["screen.use.count"].sudo()._page_settings()

    @http.route("/screen_use/note", type="jsonrpc", auth="user")
    def note(self, counts=None):
        """The counts of a page since it last handed them over. Never an error for the page."""
        try:
            with request.env.cr.savepoint():
                request.env["screen.use.count"].sudo()._note(request.env.user, counts or [])
        except psycopg2.OperationalError:
            raise  # two pages added to one row at once: Odoo plays the request again
        except Exception:
            _logger.warning("screen_use: counts not kept", exc_info=True)
        return True
