"""HR › Masters › Punch Locations (hr_work_sites with a map position)."""
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class HrPunchLocationBase(BaseModel):
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    radius_m: int | None = Field(None, ge=20, le=5000)


class HrPunchLocationCreate(HrPunchLocationBase):
    name: str = Field(min_length=1, max_length=150)
    branch_id: int | None = None
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_m: int = Field(200, ge=20, le=5000)

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class HrPunchLocationUpdate(HrPunchLocationBase):
    name: str | None = Field(None, min_length=1, max_length=150)
    branch_id: int | None = None
    is_active: bool | None = None

    @field_validator("name", mode="before")
    @classmethod
    def _strip(cls, v):
        return v.strip() if isinstance(v, str) else v


class HrPunchLocationResponse(BaseModel):
    id: int
    name: str
    branch_id: int | None = None
    branch_name: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    radius_m: int = 200
    is_active: bool = True
    map_url: str | None = None
    employees: int = 0
