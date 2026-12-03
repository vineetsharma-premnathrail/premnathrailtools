"""Accounts users come from Role & Permissions (owner, 2026-12-03)

The tick Procurement > Purchase Orders > "Accounts: make the PO" (p2p:purchase_orders.accounts_desk:edit) now decides who
the Accounts work goes to; the list in Procurement > Settings ("po_desk_users") is no longer read. So nothing changes for
the people already doing the work, each user on that saved list gets the grant as a personal extra (users.granular_permissions).
The admin can later move it to the Accounts role and remove the extra. The old setting row is left in place (unread).
Idempotent; downgrade removes only the grant this migration added to those users.

Revision ID: f2b4d6f8a0c3
Revises: e1a3c5e7f9b1
"""
import json

import sqlalchemy as sa
from alembic import op

revision = "f2b4d6f8a0c3"
down_revision = "e1a3c5e7f9b1"
branch_labels = None
depends_on = None

GRANT = "p2p:purchase_orders.accounts_desk:edit"


def _desk_user_ids(bind) -> list[int]:
    insp = sa.inspect(bind)
    if "module_settings" not in insp.get_table_names():
        return []
    row = bind.execute(sa.text("SELECT value FROM module_settings WHERE module_key = 'p2p' AND key = 'po_desk_users' "
                               "AND branch_id IS NULL")).first()
    if row is None or row[0] is None:
        return []
    value = row[0] if isinstance(row[0], list) else json.loads(row[0])
    return [int(i) for i in value if str(i).isdigit()]


def _grants(raw) -> list[str]:
    if raw is None:
        return []
    return list(raw) if isinstance(raw, list) else list(json.loads(raw))


def upgrade() -> None:
    bind = op.get_bind()
    for uid in _desk_user_ids(bind):
        row = bind.execute(sa.text("SELECT granular_permissions FROM users WHERE id = :i"), {"i": uid}).first()
        if row is None:
            continue
        grants = _grants(row[0])
        if GRANT in grants:
            continue
        bind.execute(sa.text("UPDATE users SET granular_permissions = CAST(:g AS JSON) WHERE id = :i"),
                     {"g": json.dumps(grants + [GRANT]), "i": uid})


def downgrade() -> None:
    bind = op.get_bind()
    for uid in _desk_user_ids(bind):
        row = bind.execute(sa.text("SELECT granular_permissions FROM users WHERE id = :i"), {"i": uid}).first()
        if row is None:
            continue
        grants = [g for g in _grants(row[0]) if g != GRANT]
        bind.execute(sa.text("UPDATE users SET granular_permissions = CAST(:g AS JSON) WHERE id = :i"), {"g": json.dumps(grants), "i": uid})
