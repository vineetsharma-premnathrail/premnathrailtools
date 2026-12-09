"""HR › Org Chart — the reporting tree only (owner, 2026-12-04: Positions,
reporting-change requests, the change log, snapshots and the Department /
Directory views were removed; the manager is set on the employee record and
every change shows in the record's History section).

Gate: HR › Org Chart view, or My HR view for every employee. The chart is exempt
from data scope by owner decision; HR-only details on a card need HR › Org Chart › Edit.
The older flat list `GET /hr/employees/org-chart` is untouched (the Android app reads it)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.hr.schemas.org_chart import ExportLogPayload, OrgGraphOut
from app.modules.hr.services import org_chart as chart
from app.modules.hr.services.access import require_hr_module, require_hr_tab
from app.modules.main.models.user import User

router = APIRouter(prefix="/hr/org-chart", tags=["HR Org Chart"], dependencies=[Depends(require_hr_module)])

# The chart is for everybody with HR › Org Chart or My HR.
require_chart = require_hr_tab("org_chart")  # tick decides (owner, 2026-12-09): My HR no longer opens it
require_export = require_hr_tab("org_chart", "export")


# ── The chart ───────────────────────────────────────────────────────────────

@router.get("/graph", response_model=OrgGraphOut)
def get_graph(include_workers: bool = True, include_contract: bool = False,
              db: Session = Depends(get_db), user: User = Depends(require_chart)):
    """Everybody on the chart in one payload: people, their lines, team counts, departments, and what the viewer may
    do (`can`). Contract labour is hidden unless include_contract is true (it is always counted)."""
    return chart.build_graph(db, user, include_vacant=False, include_workers=include_workers, include_contract=include_contract)


@router.post("/export-log", status_code=204)
def log_export(payload: ExportLogPayload, db: Session = Depends(get_db), user: User = Depends(require_export)):
    """The page exports PNG / PDF in the browser; this records that it happened (audit)."""
    chart.record_export(db, user, fmt=payload.format, view=payload.view, node_count=payload.node_count)
    db.commit()
    return Response(status_code=204)
