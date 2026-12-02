"""Approval stage names: Partners are now called Directors, the old Director flag "Senior manager"

Owner, 2026-12-02: in every user-visible text the company Partners (is_partner, the final approvers) are called
"Directors", and the older is_director flag is called "Senior manager", so the two never share a name. Only the
labels change - columns, rule keys (approver_rule 'partner' / 'director') and flags stay as they are.

Data: stored workflow stages that carry a code default name are renamed to the new default name, in this order:
 1. 'Director' -> 'Senior manager', except stages resolved from is_partner (rule 'partner', or rule 'user_flag'
    with rule_config flag 'is_partner'), e.g. the CRM quotation Director stage and 'Any Director' rule stages
 2. 'Partner (final approval)' -> 'Director (final approval)', and the other Partner default names
    ('Partner', 'Partner (large excess)', 'Machine approval (Partner)', 'SR closure approval (Partner)').
Past approval request steps (approval_request_steps.stage_name) keep the names they were recorded with.
Stages an admin renamed to anything else are not touched. Idempotent; skipped when the table is missing.

Revision ID: c6e8a0b2d4f7
Revises: b4d6f8a0c2e5
"""
import sqlalchemy as sa
from alembic import op

revision = "c6e8a0b2d4f7"
down_revision = "b4d6f8a0c2e5"
branch_labels = None
depends_on = None

STAGES = "approval_workflow_stages"
PARTNER_NAMES = (
    ("Partner (final approval)", "Director (final approval)"),
    ("Partner (large excess)", "Director (large excess)"),
    ("Machine approval (Partner)", "Machine approval (Director)"),
    ("SR closure approval (Partner)", "SR closure approval (Director)"),
    ("Partner", "Director"),
)

# A stage resolved from the is_partner flag already means the (new) Directors: the 'partner' rule, or a
# 'user_flag' stage whose rule_config {"flag": ...} names is_partner. Those keep the name 'Director'.
NOT_PARTNER_BASED = ("approver_rule <> 'partner' AND NOT (approver_rule = 'user_flag' "
                     "AND COALESCE(rule_config ->> 'flag', '') = 'is_partner')")


def _has_table() -> bool:
    return STAGES in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    if not _has_table():
        return
    bind = op.get_bind()
    # The old Director flag first, so the renamed Partner stages below are not caught by it.
    bind.execute(sa.text(f"UPDATE {STAGES} SET name = 'Senior manager' WHERE name = 'Director' AND {NOT_PARTNER_BASED}"))
    for old, new in PARTNER_NAMES:
        bind.execute(sa.text(f"UPDATE {STAGES} SET name = :new WHERE name = :old"), {"old": old, "new": new})


def downgrade() -> None:
    if not _has_table():
        return
    bind = op.get_bind()
    for old, new in PARTNER_NAMES:
        bind.execute(sa.text(f"UPDATE {STAGES} SET name = :old WHERE name = :new"), {"old": old, "new": new})
    bind.execute(sa.text(f"UPDATE {STAGES} SET name = 'Director' WHERE name = 'Senior manager' AND {NOT_PARTNER_BASED}"))
