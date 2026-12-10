"""The rows written before the models stopped keeping who wrote them, and when, forget it.

Odoo filled four columns on each row: the person who made it, the person
who last changed it, and the instant of each. The models no longer have
them; the tables lose them here.
"""

TABLES = ("screen_use_gesture", "screen_use_profile", "screen_use_count")
COLUMNS = ("create_uid", "create_date", "write_uid", "write_date")


def migrate(cr, version):
    for table in TABLES:
        for column in COLUMNS:
            cr.execute(f'ALTER TABLE IF EXISTS "{table}" DROP COLUMN IF EXISTS "{column}"')
