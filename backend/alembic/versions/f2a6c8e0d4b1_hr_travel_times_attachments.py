"""HR travel - departure/return time + attachments (owner, 2026-12-04)

- hr_travel_requests.depart_time / return_time: optional time of day next to
  the departure and return dates.
- hr_travel_attachments: tickets, bookings, approval letters... on a travel
  request (many per request, files kept in SharePoint).

Expense claims stay in the database untouched (only the screens were removed).

Idempotent.

Revision ID: f2a6c8e0d4b1
Revises: 293359aef091
"""
import sqlalchemy as sa
from alembic import op

revision = "f2a6c8e0d4b1"
down_revision = "293359aef091"
branch_labels = None
depends_on = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def _columns(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    existing = _tables()
    if "hr_travel_requests" in existing:
        cols = _columns("hr_travel_requests")
        if "depart_time" not in cols:
            op.add_column("hr_travel_requests", sa.Column("depart_time", sa.Time(), nullable=True))
        if "return_time" not in cols:
            op.add_column("hr_travel_requests", sa.Column("return_time", sa.Time(), nullable=True))

    if "hr_travel_attachments" not in existing:
        op.create_table(
            "hr_travel_attachments",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("travel_request_id", sa.Integer(),
                      sa.ForeignKey("hr_travel_requests.id", ondelete="CASCADE"), nullable=False),
            sa.Column("doc_type", sa.String(30), nullable=False, server_default="other"),
            sa.Column("filename", sa.String(255), nullable=False),
            sa.Column("file_path", sa.String(1000), nullable=False),
            sa.Column("file_url", sa.String(1000), nullable=True),
            sa.Column("file_size", sa.Integer(), nullable=True),
            sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        )
        op.create_index("ix_hr_travel_attachments_travel_request_id", "hr_travel_attachments", ["travel_request_id"])


def downgrade() -> None:
    existing = _tables()
    if "hr_travel_attachments" in existing:
        op.drop_index("ix_hr_travel_attachments_travel_request_id", table_name="hr_travel_attachments")
        op.drop_table("hr_travel_attachments")
    if "hr_travel_requests" in existing:
        cols = _columns("hr_travel_requests")
        if "return_time" in cols:
            op.drop_column("hr_travel_requests", "return_time")
        if "depart_time" in cols:
            op.drop_column("hr_travel_requests", "depart_time")
