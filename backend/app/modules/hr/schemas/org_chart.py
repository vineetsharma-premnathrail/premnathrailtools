"""HR › Org Chart — request and response schemas.

Requests forbid unknown fields (a typo is refused, never ignored). Responses
never carry a PII column of the employee record (HrEmployeeProfile.PII_FIELDS):
the chart shows a person's business identity only. Record links are signed by
the record-refs middleware (`<key>_ref` next to every id when the client asks)."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ── Graph ───────────────────────────────────────────────────────────────────

class OrgInfo(BaseModel):
    name: Optional[str] = None
    fy_label: Optional[str] = None


class OrgCounts(BaseModel):
    employees: int = 0               # people on the chart, contract labour not included
    workers: int = 0                 # of them: people without a portal login
    departments: int = 0             # departments that have at least one person or open seat
    levels: int = 0                  # depth of the reporting tree (people with no line at all do not add a level)
    positions: int = 0               # seats that are not closed
    vacant: int = 0                  # open seats of active positions
    contract_labour: int = 0         # contract labour, shown or hidden
    no_reporting_line: int = 0       # people with no manager and nobody reporting to them


class OrgNodeHr(BaseModel):
    """Only returned to HR editors (HR › Org Chart › Edit)."""
    employment_status: Optional[str] = None
    worker_type: Optional[str] = None
    grade: Optional[str] = None
    date_of_joining: Optional[date] = None
    pending_change_no: Optional[str] = None
    structure_mismatch: bool = False
    over_headcount: bool = False
    manager_left: bool = False
    manager_not_in_hr: bool = False   # the manager has no HR employee record yet; the line passes through to the next one up


class OrgNodeOut(BaseModel):
    key: str                          # "u5" person with login, "p12" person without login, "v7" vacant seat (position id)
    kind: Literal["person", "vacant"]
    user_id: Optional[int] = None
    profile_id: Optional[int] = None
    name: str
    employee_code: Optional[str] = None
    designation: Optional[str] = None
    department_id: Optional[int] = None
    department: Optional[str] = None
    branch_id: Optional[int] = None
    branch: Optional[str] = None
    photo_url: Optional[str] = None
    work_email: Optional[str] = None
    has_login: bool = False
    # A Director (Company Info › Directors): drawn on the top row of the chart.
    is_director: bool = False
    position_id: Optional[int] = None
    position_code: Optional[str] = None
    position_title: Optional[str] = None
    manager_key: Optional[str] = None
    direct_count: int = 0
    total_count: int = 0
    vacant_seats: Optional[int] = None    # person: open seats hanging directly under them; vacant card: seats open
    vacant_since: Optional[date] = None
    hr: Optional[OrgNodeHr] = None


class OrgEdgeOut(BaseModel):
    source: str
    target: str
    kind: Literal["reports", "vacancy"] = "reports"


class OrgDeptOut(BaseModel):
    id: int
    name: str
    code: Optional[str] = None
    branch_id: Optional[int] = None
    branch: Optional[str] = None
    head_keys: list[str] = []
    member_count: int = 0
    vacant_seats: int = 0


class OrgCan(BaseModel):
    manage_positions: bool = False
    create_positions: bool = False
    delete_positions: bool = False
    propose: bool = False
    approve: bool = False
    export: bool = False
    view_log: bool = False
    view_snapshots: bool = False
    create_snapshot: bool = False
    view_hr_extras: bool = False


class OrgDataCheck(BaseModel):
    """HR editors only: what the chart had to repair to draw itself."""
    loops: list[list[str]] = []       # names in each reporting loop that was broken for display
    manager_left: list[str] = []      # people whose manager is no longer on the chart (left, deactivated or hidden)
    manager_not_in_hr: list[str] = []  # people whose manager has no HR employee record yet


class OrgGraphOut(BaseModel):
    generated_at: datetime
    as_of_date: date
    org: OrgInfo
    counts: OrgCounts
    nodes: list[OrgNodeOut]
    edges: list[OrgEdgeOut]
    departments: list[OrgDeptOut]
    can: OrgCan = OrgCan()
    reporting_change_enabled: Optional[bool] = None   # only for viewers who may propose
    data_check: Optional[OrgDataCheck] = None


class ExportLogPayload(_Strict):
    format: Literal["png", "pdf"]
    view: str = Field("hierarchy", max_length=30)
    node_count: int = Field(0, ge=0, le=100000)
