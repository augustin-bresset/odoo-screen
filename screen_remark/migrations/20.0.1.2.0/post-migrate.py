"""The remarks made before there were places get theirs.

Their `place` may have been computed by an older rule: it is computed
again first, so that a place and the remarks made there agree.
"""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    env["screen.remark"]._place_all()
