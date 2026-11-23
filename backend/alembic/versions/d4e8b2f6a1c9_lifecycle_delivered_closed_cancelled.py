"""lifecycle stage: Closed / Delivered split into Delivered, Closed, Cancelled; machine statuses
Manufacturing Under Progress / Work in Progress removed (owner, 2026-11-23)

* pm_projects / erp_projects lifecycle_stage 'closed' (was labelled "Closed / Delivered") -> 'delivered';
  'closed' now means the project is fully closed and 'cancelled' is new.
* machines whose operational status was 'cancel' get the stage 'cancelled'.
* machine status 'manufacturing_under_progress' / 'work_in_progress' -> 'active' (where the machine
  is in its build / site work is the stage now; the stage itself is left for the owner to correct).

Revision ID: d4e8b2f6a1c9
Revises: a3d9f1c7e5b8
Create Date: 2026-11-23
"""
from alembic import op

revision = "d4e8b2f6a1c9"
down_revision = "a3d9f1c7e5b8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE pm_projects SET lifecycle_stage = 'delivered' WHERE lifecycle_stage = 'closed'")
    op.execute("UPDATE erp_projects SET lifecycle_stage = 'delivered' WHERE lifecycle_stage = 'closed'")
    op.execute("UPDATE erp_projects SET lifecycle_stage = 'cancelled' "
               "WHERE status = 'cancel' AND pm_project_id IS NULL")
    op.execute("UPDATE erp_projects SET status = 'active' "
               "WHERE status IN ('manufacturing_under_progress', 'work_in_progress')")


def downgrade() -> None:
    # The removed statuses are not restored (they said nothing the stage does not say).
    op.execute("UPDATE pm_projects SET lifecycle_stage = 'closed' WHERE lifecycle_stage IN ('delivered', 'cancelled')")
    op.execute("UPDATE erp_projects SET lifecycle_stage = 'closed' WHERE lifecycle_stage IN ('delivered', 'cancelled')")
