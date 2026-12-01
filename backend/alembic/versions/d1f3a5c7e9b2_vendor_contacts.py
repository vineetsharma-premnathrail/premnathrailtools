"""Vendors: several contact people, each with several phones and emails (vendors.contacts, JSON)

Owner, 2026-12-01: the vendor form lets the user add more than one contact person and more than one phone and email
per person. The first contact stays copied into contact_name / contact_phone / contact_email, which mails, exports and
Finance keep reading. Existing vendors are backfilled with their single contact as the first entry.

Idempotent (inspector-guarded). Downgrade drops only the new column, if present.

Revision ID: d1f3a5c7e9b2
Revises: c8e2a4f6b9d1
"""
import sqlalchemy as sa
from alembic import op

revision = "d1f3a5c7e9b2"
down_revision = "c8e2a4f6b9d1"
branch_labels = None
depends_on = None

TABLE = "vendors"
COL = "contacts"


def _has_column() -> bool:
    insp = sa.inspect(op.get_bind())
    return TABLE in insp.get_table_names() and COL in {c["name"] for c in insp.get_columns(TABLE)}


def upgrade() -> None:
    if _has_column():
        return
    op.add_column(TABLE, sa.Column(COL, sa.JSON(), nullable=True))
    # Each existing vendor's single contact becomes its first (main) contact.
    op.execute("""
        UPDATE vendors SET contacts = json_build_array(json_build_object(
            'name', COALESCE(contact_name, ''),
            'designation', NULL,
            'phones', CASE WHEN contact_phone IS NULL OR btrim(contact_phone) = '' THEN '[]'::json ELSE json_build_array(contact_phone) END,
            'emails', CASE WHEN contact_email IS NULL OR btrim(contact_email) = '' THEN '[]'::json ELSE json_build_array(contact_email) END))
        WHERE COALESCE(btrim(contact_name), '') <> '' OR COALESCE(btrim(contact_phone), '') <> '' OR COALESCE(btrim(contact_email), '') <> ''
    """)


def downgrade() -> None:
    if _has_column():
        op.drop_column(TABLE, COL)
