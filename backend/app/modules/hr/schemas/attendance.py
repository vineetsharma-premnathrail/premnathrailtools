from datetime import date, datetime, time
from typing import Literal

from pydantic import BaseModel, Field, model_validator

AttendanceStatus = Literal["present", "absent", "half_day", "on_leave", "holiday", "weekly_off", "on_duty", "work_from_home"]
RegularizableStatus = Literal["present", "half_day", "on_duty", "work_from_home"]


# ── Attendance rows ──────────────────────────────────────────────────────
class HrAttendanceCreate(BaseModel):
    """Upsert one employee's attendance for one date (HR). The employee is the HR record
    (`profile_id`); `user_id` (the attached account) is still accepted for installed apps."""

    profile_id: int | None = None
    user_id: int | None = None
    attendance_date: date
    status: AttendanceStatus
    check_in: time | None = None
    check_out: time | None = None
    remarks: str | None = Field(None, max_length=1000)

    @model_validator(mode="after")
    def _needs_employee(self):
        if not self.profile_id and not self.user_id:
            raise ValueError("Say which employee to mark: send profile_id (the HR employee record). Pick the employee from the list again.")
        return self


class HrAttendanceBulkPayload(BaseModel):
    attendance_date: date
    profile_ids: list[int] | None = Field(None, max_length=2000)   # HR employee records (preferred)
    user_ids: list[int] | None = Field(None, max_length=2000)      # still accepted: resolved to the attached record
    status: AttendanceStatus
    remarks: str | None = Field(None, max_length=1000)
    overwrite_existing: bool = True

    @model_validator(mode="after")
    def _needs_employees(self):
        if not self.profile_ids and not self.user_ids:
            raise ValueError("Pick at least one employee: send profile_ids (the HR employee records) for the day.")
        return self


class HrAttendanceCheckPayload(BaseModel):
    """My HR check-in / check-out: the phone's position at that moment
    (browser geolocation) — services/geo_punch.py checks it again."""
    remarks: str | None = Field(None, max_length=500)
    latitude: float | None = None
    longitude: float | None = None
    accuracy_m: float | None = None
    # The app reports when Android says the position came from a fake-location app.
    is_mocked: bool | None = None
    # Required when the phone is outside every punch location.
    reason: str | None = Field(None, max_length=500)


class HrAttendanceResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    user_id: int | None = None
    profile_id: int | None = None
    attendance_date: date
    status: str
    check_in: datetime | None = None
    check_out: datetime | None = None
    shift_id: int | None = None
    source: str
    remarks: str | None = None
    marked_by_id: int | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    check_in_time: str | None = None
    check_out_time: str | None = None
    late_minutes: int | None = None


# ── Regularizations ──────────────────────────────────────────────────────
class HrAttendanceRegularizationCreate(BaseModel):
    attendance_date: date
    requested_status: RegularizableStatus
    check_in: time | None = None
    check_out: time | None = None
    reason: str = Field(..., min_length=3, max_length=1000)


class HrAttendanceRegularizationDecisionPayload(BaseModel):
    remarks: str | None = Field(None, max_length=1000)


class HrAttendanceRegularizationResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: int
    request_no: str
    user_id: int | None = None
    profile_id: int | None = None
    attendance_date: date
    requested_status: str
    check_in: datetime | None = None
    check_out: datetime | None = None
    reason: str | None = None
    status: str
    approver_id: int | None = None
    decided_by_id: int | None = None
    decided_at: datetime | None = None
    decision_remarks: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    check_in_time: str | None = None
    check_out_time: str | None = None
    user_name: str | None = None
    user_email: str | None = None
    employee_name: str | None = None      # person_name(): the account's name, else the record's
    has_login: bool = True
    login_active: bool = True             # an attached account that can sign in (has_login = an account is attached)
    entered_by_name: str | None = None    # set only when HR entered it for the employee
    employee_code: str | None = None
    department_name: str | None = None
    approver_name: str | None = None
    decided_by_name: str | None = None
    current_status: str | None = None
    can_decide: bool = False
    can_cancel: bool = False
    # Central approval engine request (None = submitted before the cut-over).
    approval_request_id: int | None = None
