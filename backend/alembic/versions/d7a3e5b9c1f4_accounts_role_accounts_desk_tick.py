"""Accounts role: "Accounts: make the PO" tick + organization-wide Procurement scope (owner, 2026-12-07)

Send to Accounts routes work to users holding p2p:purchase_orders.accounts_desk:edit (rfq_handoff.py); the seeded
Accounts role never carried it, so with nobody ticked Send to Accounts failed with 409. The Accounts role must also see
ALL purchase orders (Procurement data scope = organization).

For the existing roles named "Accounts - Purchase Orders" or "PO Desk (Accounts)" only:
  * append p2p:purchase_orders.accounts_desk:view and :edit when missing (ticks are never removed);
  * set data_scopes["p2p"] = "organization" only when it is unset or narrower (a wider/equal value is kept).
No other role is touched. A fresh install gets the same through default_access.apply_po_desk_defaults.
Idempotent; re-running changes nothing.

Downgrade is a no-op: the ticks / scope may since have been granted or edited by the admin, and removing them would
silently break Send to Accounts. Remove them from Organization > Role & Permissions if ever needed.

Revision ID: d7a3e5b9c1f4
Revises: c4f2a8e6d1b9
Create Date: 2026-12-07
"""
import sqlalchemy as sa
from alembic import op

revision = "d7a3e5b9c1f4"
down_revision = "c4f2a8e6d1b9"
branch_labels = None
depends_on = None

ROLE_NAMES = ("accounts - purchase orders", "po desk (accounts)")
TICKS = ("p2p:purchase_orders.accounts_desk:view", "p2p:purchase_orders.accounts_desk:edit")
SCOPE_ORDER = ("own", "assigned", "department", "plant", "multi_plant", "organization")  # narrow -> wide (core/data_scope.py)

_roles = sa.table("roles", sa.column("id", sa.Integer), sa.column("name", sa.String),
                  sa.column("permissions", sa.JSON), sa.column("data_scopes", sa.JSON))


def apply_accounts_role_access(conn) -> int:
    """Additive fix-up of the Accounts role rows; returns how many rows were changed."""
    changed = 0
    rows = conn.execute(sa.select(_roles.c.id, _roles.c.permissions, _roles.c.data_scopes)
                        .where(sa.func.lower(_roles.c.name).in_(ROLE_NAMES))).all()
    for row in rows:
        perms = list(row.permissions or [])
        scopes = dict(row.data_scopes or {})
        new_perms = perms + [t for t in TICKS if t not in perms]
        cur = scopes.get("p2p")
        if cur not in SCOPE_ORDER:
            scopes["p2p"] = "organization"
        elif SCOPE_ORDER.index(cur) < SCOPE_ORDER.index("organization"):
            scopes["p2p"] = "organization"
        if new_perms == perms and scopes == (row.data_scopes or {}):
            continue
        conn.execute(sa.update(_roles).where(_roles.c.id == row.id).values(permissions=new_perms, data_scopes=scopes))
        changed += 1
    return changed


def upgrade() -> None:
    apply_accounts_role_access(op.get_bind())


def downgrade() -> None:
    pass  # see the module docstring: the grant is additive and may have been edited since
