"""RFQ CC, Send to Accounts handoffs, RFQ reopen requests, PO desk release / close fields

Adds rfqs.stage (+ back-fill), rfq_notify_users, rfq_reopen_requests, rfq_vendor_handoffs,
rfq_shared_documents, the PO desk columns on p2p_purchase_orders / p2p_purchase_order_items, and
seeds the "Accounts - Purchase Orders" role (no members; it holds Procurement > Purchase Orders ticks) and the p2p.rfq_reopen approval workflow when absent.

Idempotent (inspector-guarded) so a re-run or a half-applied DB is safe. Nothing is dropped on
upgrade; existing POs keep store_release_required = false (released by approval alone, as before).

Revision ID: a5c7e9b1d3f6
Revises: f4b8d2a6c0e1
Create Date: 2026-11-26
"""
import sqlalchemy as sa
from alembic import op

revision = "a5c7e9b1d3f6"
down_revision = "f4b8d2a6c0e1"
branch_labels = None
depends_on = None

_PO = "p2p_purchase_orders"
_PO_ITEM = "p2p_purchase_order_items"
_FK_RELEASED_BY = "fk_p2p_purchase_orders_released_to_store_by_id_users"
_FK_CLOSED_BY = "fk_p2p_purchase_orders_closed_by_id_users"


def _tz() -> sa.DateTime:
    return sa.DateTime(timezone=True)


def _ts_columns() -> list[sa.Column]:
    return [
        sa.Column("created_at", _tz(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", _tz(), server_default=sa.func.now(), nullable=False),
    ]


def _has_index(insp, table: str, name: str) -> bool:
    return any(ix["name"] == name for ix in insp.get_indexes(table))


def _ensure_index(table: str, name: str, columns: list[str], **kw) -> None:
    insp = sa.inspect(op.get_bind())
    if not _has_index(insp, table, name):
        op.create_index(name, table, columns, **kw)


def _add_columns(table: str, columns: list[sa.Column]) -> None:
    existing = {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}
    for col in columns:
        if col.name not in existing:
            op.add_column(table, col)


def _ensure_fk(table: str, name: str, column: str, ref_table: str) -> None:
    insp = sa.inspect(op.get_bind())
    if (column,) not in {tuple(fk["constrained_columns"]) for fk in insp.get_foreign_keys(table)}:
        op.create_foreign_key(name, table, ref_table, [column], ["id"], ondelete="SET NULL")


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # 1.1 rfqs.stage + index + back-fill -------------------------------------------------------
    _add_columns("rfqs", [sa.Column("stage", sa.String(20), nullable=True)])
    _ensure_index("rfqs", "ix_rfqs_stage", ["stage"])
    # RFQs without a live PO move to the new flow (vendor selection); RFQs that already made POs
    # (legacy buyer upload) and the Before-PO plumbing stay NULL and keep working as before.
    # Only rows still NULL are touched, so a re-run never overwrites a later stage.
    bind.execute(sa.text(
        "UPDATE rfqs SET stage = 'selection' WHERE stage IS NULL "
        "AND (source IS NULL OR source <> 'before_po') "
        "AND NOT EXISTS (SELECT 1 FROM p2p_purchase_orders po "
        "WHERE po.rfq_id = rfqs.id AND po.status <> 'cancelled')"
    ))

    # 1.2 rfq_notify_users ---------------------------------------------------------------------
    if not insp.has_table("rfq_notify_users"):
        op.create_table(
            "rfq_notify_users",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rfq_id", sa.Integer(), sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("added_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("notified_at", _tz(), nullable=True),
            *_ts_columns(),
            sa.UniqueConstraint("rfq_id", "user_id", name="uq_rfq_notify_user"),
        )
    _ensure_index("rfq_notify_users", "ix_rfq_notify_users_rfq_id", ["rfq_id"])
    _ensure_index("rfq_notify_users", "ix_rfq_notify_users_user_id", ["user_id"])

    # 1.5 rfq_reopen_requests (before handoffs: handoffs point at it) ---------------------------
    if not insp.has_table("rfq_reopen_requests"):
        op.create_table(
            "rfq_reopen_requests",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rfq_id", sa.Integer(), sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
            sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("decided_at", _tz(), nullable=True),
            sa.Column("decided_summary", sa.Text(), nullable=True),
            sa.Column("approval_request_id", sa.Integer(),
                      sa.ForeignKey("approval_requests.id", ondelete="SET NULL"), nullable=True),
            *_ts_columns(),
        )
    # A DB that got the table from an earlier run of this revision gains the column here.
    _add_columns("rfq_reopen_requests", [sa.Column("approval_request_id", sa.Integer(), nullable=True)])
    _ensure_fk("rfq_reopen_requests", "fk_rfq_reopen_requests_approval_request_id", "approval_request_id", "approval_requests")
    _ensure_index("rfq_reopen_requests", "ix_rfq_reopen_requests_approval_request_id", ["approval_request_id"])
    _ensure_index("rfq_reopen_requests", "ix_rfq_reopen_requests_rfq_id", ["rfq_id"])
    _ensure_index("rfq_reopen_requests", "uq_rfq_reopen_pending", ["rfq_id"], unique=True,
                  postgresql_where=sa.text("status = 'pending'"), sqlite_where=sa.text("status = 'pending'"))

    # 1.3 rfq_vendor_handoffs ------------------------------------------------------------------
    if not insp.has_table("rfq_vendor_handoffs"):
        op.create_table(
            "rfq_vendor_handoffs",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("rfq_id", sa.Integer(), sa.ForeignKey("rfqs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("vendor_quotation_id", sa.Integer(),
                      sa.ForeignKey("p2p_vendor_quotations.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("vendor_id", sa.Integer(), sa.ForeignKey("vendors.id", ondelete="SET NULL"), nullable=True),
            sa.Column("vendor_name", sa.String(255), nullable=False),
            sa.Column("is_new_vendor", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("sent_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("sent_at", _tz(), nullable=False),
            sa.Column("note", sa.Text(), nullable=True),
            sa.Column("mail_status", sa.String(20), nullable=True),
            sa.Column("mail_error", sa.Text(), nullable=True),
            sa.Column("withdrawn_at", _tz(), nullable=True),
            sa.Column("withdrawn_reason", sa.Text(), nullable=True),
            sa.Column("reopen_request_id", sa.Integer(),
                      sa.ForeignKey("rfq_reopen_requests.id", ondelete="SET NULL"), nullable=True),
            sa.Column("papers_checked_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("papers_checked_at", _tz(), nullable=True),
            sa.Column("papers_check_note", sa.Text(), nullable=True),
            *_ts_columns(),
        )
    # KYC columns (a DB that got the table from an earlier run of this revision gains them here).
    _add_columns("rfq_vendor_handoffs", [
        sa.Column("papers_checked_by_id", sa.Integer(), nullable=True),
        sa.Column("papers_checked_at", _tz(), nullable=True),
        sa.Column("papers_check_note", sa.Text(), nullable=True),
    ])
    _ensure_fk("rfq_vendor_handoffs", "fk_rfq_vendor_handoffs_papers_checked_by_id_users", "papers_checked_by_id", "users")
    _ensure_index("rfq_vendor_handoffs", "ix_rfq_vendor_handoffs_rfq_id", ["rfq_id"])
    _ensure_index("rfq_vendor_handoffs", "ix_rfq_vendor_handoffs_vendor_quotation_id", ["vendor_quotation_id"])
    _ensure_index("rfq_vendor_handoffs", "ix_rfq_vendor_handoffs_reopen_request_id", ["reopen_request_id"])
    _ensure_index("rfq_vendor_handoffs", "uq_rfq_vendor_handoffs_live", ["rfq_id", "vendor_quotation_id"], unique=True,
                  postgresql_where=sa.text("withdrawn_at IS NULL"), sqlite_where=sa.text("withdrawn_at IS NULL"))

    # 1.4 rfq_shared_documents -----------------------------------------------------------------
    if not insp.has_table("rfq_shared_documents"):
        op.create_table(
            "rfq_shared_documents",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("handoff_id", sa.Integer(),
                      sa.ForeignKey("rfq_vendor_handoffs.id", ondelete="CASCADE"), nullable=False),
            sa.Column("vendor_document_id", sa.Integer(),
                      sa.ForeignKey("vendor_documents.id", ondelete="SET NULL"), nullable=True),
            sa.Column("doc_type", sa.String(30), nullable=False),
            sa.Column("file_name", sa.String(255), nullable=False),
            sa.Column("file_size", sa.Integer(), nullable=True),
            sa.Column("shared_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            *_ts_columns(),
            sa.UniqueConstraint("handoff_id", "vendor_document_id", name="uq_rfq_shared_documents_handoff_doc"),
        )
    _ensure_index("rfq_shared_documents", "ix_rfq_shared_documents_handoff_id", ["handoff_id"])
    _ensure_index("rfq_shared_documents", "ix_rfq_shared_documents_vendor_document_id", ["vendor_document_id"])

    # 1.6 / 1.7 PO header + line columns (NOT NULL ones carry a server default: live tables) ----
    _add_columns(_PO, [
        sa.Column("store_release_required", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("released_to_store_at", _tz(), nullable=True),
        sa.Column("released_to_store_by_id", sa.Integer(), nullable=True),
        sa.Column("closed_at", _tz(), nullable=True),
        sa.Column("closed_by_id", sa.Integer(), nullable=True),
        sa.Column("close_reason", sa.Text(), nullable=True),
    ])
    _ensure_fk(_PO, _FK_RELEASED_BY, "released_to_store_by_id", "users")
    _ensure_fk(_PO, _FK_CLOSED_BY, "closed_by_id", "users")
    _add_columns(_PO_ITEM, [sa.Column("closed_short_qty", sa.Float(), nullable=False, server_default="0")])

    # 1.8 seed: Accounts role + p2p.rfq_reopen workflow, only when absent -----------------------
    from app.modules.p2p.default_access import apply_po_desk_defaults

    apply_po_desk_defaults(bind)


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # Seeded role / workflow: removed only while untouched by use (workflow with no requests, role with
    # no members); otherwise the admin owns them now and they stay.
    from app.modules.p2p.default_access import PO_DESK_ROLE_NAME, PO_DESK_ROLE_OLD_NAME, RFQ_REOPEN_KEY

    if insp.has_table("approval_workflows") and insp.has_table("approval_requests"):
        bind.execute(sa.text(
            "DELETE FROM approval_workflows WHERE key = :k AND NOT EXISTS "
            "(SELECT 1 FROM approval_requests r WHERE r.workflow_key = :k)"), {"k": RFQ_REOPEN_KEY})
    if insp.has_table("roles") and insp.has_table("user_roles"):
        bind.execute(sa.text(
            "DELETE FROM roles WHERE lower(name) IN (lower(:n), lower(:o)) AND NOT EXISTS "
            "(SELECT 1 FROM user_roles ur WHERE ur.role_id = roles.id)"), {"n": PO_DESK_ROLE_NAME, "o": PO_DESK_ROLE_OLD_NAME})

    existing_item = {c["name"] for c in insp.get_columns(_PO_ITEM)}
    if "closed_short_qty" in existing_item:
        op.drop_column(_PO_ITEM, "closed_short_qty")

    for fk in insp.get_foreign_keys(_PO):
        if fk.get("name") and fk["constrained_columns"] in (["released_to_store_by_id"], ["closed_by_id"]):
            op.drop_constraint(fk["name"], _PO, type_="foreignkey")
    existing_po = {c["name"] for c in insp.get_columns(_PO)}
    for name in ("close_reason", "closed_by_id", "closed_at", "released_to_store_by_id",
                 "released_to_store_at", "store_release_required"):
        if name in existing_po:
            op.drop_column(_PO, name)

    for table in ("rfq_shared_documents", "rfq_vendor_handoffs", "rfq_reopen_requests", "rfq_notify_users"):
        if sa.inspect(bind).has_table(table):
            op.drop_table(table)  # drops its indexes with it

    if "stage" in {c["name"] for c in sa.inspect(bind).get_columns("rfqs")}:
        if _has_index(sa.inspect(bind), "rfqs", "ix_rfqs_stage"):
            op.drop_index("ix_rfqs_stage", table_name="rfqs")
        op.drop_column("rfqs", "stage")
