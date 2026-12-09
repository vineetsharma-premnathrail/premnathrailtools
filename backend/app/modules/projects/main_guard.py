"""A main project carries no work of its own (owner, 2026-12-09).

Every module that books work, money or stock against a PM project (PR, PO, GRN,
material issue, reservation, BOM, design request, work order, inspection, R&D
task, ...) uses these two helpers so a main project never appears in its
pickers and is refused on save with a real reason.
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Query, Session

from app.modules.projects.models.project import PmProject


def only_workable(query: Query) -> Query:
    """Filter a query over PmProject down to projects that can carry work (not main projects)."""
    return query.filter(PmProject.project_kind != "main")


def is_main(db: Session, project_id: int | None) -> bool:
    if not project_id:
        return False
    p = db.get(PmProject, project_id)
    return bool(p and p.project_kind == "main")


def assert_workable_project(db: Session, project_id: int | None, what: str) -> None:
    """422 when `project_id` is a main project. `what` names the record, e.g. 'a purchase request'."""
    if not project_id:
        return
    p = db.get(PmProject, project_id)
    if p is not None and p.project_kind == "main":
        raise HTTPException(
            status_code=422,
            detail=(f"{p.project_code} {p.name} is a main project - it only groups its sub projects and "
                    f"carries no work of its own, so {what} can't be booked on it. "
                    f"Pick one of its sub projects instead."),
        )
