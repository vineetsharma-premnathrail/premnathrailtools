"""Procurement: no "Move to GRN" any more (owner, 2026-12-09) - a PO Accounts uploaded goes to the store with its final
approval (p2p/po_desk.py release_on_approval). Data only: every such PO that is already approved (its latest approval
request is approved, PO not draft / cancelled) but was never moved gets released_to_store_at = now, so the store can
receive it at once. released_to_store_by_id stays empty (nobody clicked). Idempotent; downgrade changes nothing.

Revision ID: b5d8e1f3a7c9
Revises: a7c4e2f9b1d3
"""
import sqlalchemy as sa
from alembic import op

revision = "b5d8e1f3a7c9"
down_revision = "a7c4e2f9b1d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    res = bind.execute(sa.text("""
        UPDATE p2p_purchase_orders po SET released_to_store_at = CURRENT_TIMESTAMP
        WHERE po.store_release_required IS TRUE
          AND po.released_to_store_at IS NULL
          AND po.status NOT IN ('draft', 'cancelled')
          AND (SELECT r.status FROM approval_requests r
               WHERE r.entity_type = 'p2p_purchase_order' AND r.entity_id = po.id
               ORDER BY r.id DESC LIMIT 1) = 'approved'
    """))
    print(f"p2p_purchase_orders: {res.rowcount} approved Accounts PO(s) sent to the store (Move to GRN removed)")


def downgrade() -> None:
    pass  # the store may already have received against them; nothing to take back
