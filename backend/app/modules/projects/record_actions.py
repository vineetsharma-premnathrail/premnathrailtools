"""Edit / delete / cancel helpers for Project Management records (owner request, 2026-12-10).

* `external_links` — what other modules still point at a project (any table with a foreign key to the
  project, its units, milestones or tasks that Project Management does not own). An admin may delete a
  project past the normal "Planning only" rule (core/admin_override.py) only when this list is empty.
* `purge_project_work` — removes the project's own work (milestones, tasks, remarks, time, chat, file rows)
  before an admin-override delete. No commit; the SharePoint files go after the commit (`delete_files_after_commit`).
* `own_post_lock` — the rule for correcting or removing a remark / comment / chat message: its
  author, the same day, until someone else has written after it. Admins may override with a reason.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.reporting.dates import ist_date, today_ist
from app.db.base import Base
from app.modules.main.models.user import User
from app.modules.projects.models.document import PmProjectDocument
from app.modules.projects.models.element import PmProjectElement
from app.modules.projects.models.milestone import PmProjectMilestone
from app.modules.projects.models.project import PmProject
from app.modules.projects.models.task import PmMilestoneMessage, PmProjectTask, PmTaskSubtask, PmTaskTimeLog, PmTaskUpdate

# Tables Project Management owns: rows in them go with the project.
OWN_TABLES = {"pm_projects", "pm_project_elements", "pm_project_milestones", "pm_project_tasks", "pm_task_subtasks",
              "pm_task_updates", "pm_task_time_logs", "pm_milestone_messages", "pm_project_documents"}

# Plain words for the tables that most often point at a project.
_TABLE_WORDS = {
    "erp_projects": "a registered machine", "p2p_requests": "purchase requisitions", "p2p_request_items": "purchase requisition lines",
    "p2p_purchase_orders": "purchase orders", "p2p_goods_receipts": "goods receipts", "store_material_issues": "store issues",
    "store_material_issue_items": "store issue lines", "store_stock_reservations": "stock reservations",
    "rnd_project_tasks": "R&D tasks", "rnd_documents": "R&D documents", "design_requests": "design requests",
    "design_task_deliverables": "design deliverables", "design_boms": "design BOMs", "design_documents": "design documents",
    "design_change_requests": "design change requests", "design_change_notices": "design change notices",
    "design_submissions": "design submissions", "production_work_orders": "production work orders",
    "quality_inspection_lots": "quality inspection lots", "quality_inspection_calls": "quality inspection calls",
}


def _ids(db: Session, project_id: int) -> dict[str, list[int]]:
    return {
        "pm_projects": [project_id],
        "pm_project_elements": [i for (i,) in db.query(PmProjectElement.id).filter(PmProjectElement.project_id == project_id).all()],
        "pm_project_milestones": [i for (i,) in db.query(PmProjectMilestone.id).filter(PmProjectMilestone.project_id == project_id).all()],
        "pm_project_tasks": [i for (i,) in db.query(PmProjectTask.id).filter(PmProjectTask.project_id == project_id).all()],
    }


def external_links(db: Session, project_id: int) -> list[str]:
    """'3 purchase requisitions', 'a registered machine' ... — records of other modules that point at the
    project or at its units / milestones / tasks. Empty: nothing outside Project Management uses it."""
    ids = _ids(db, project_id)
    out: list[str] = []
    for table in Base.metadata.tables.values():
        if table.name in OWN_TABLES:
            continue
        n = 0
        for fk in table.foreign_keys:
            target = fk.column.table.name
            wanted = ids.get(target)
            if not wanted:
                continue
            n += db.execute(select(func.count()).select_from(table).where(fk.parent.in_(wanted))).scalar() or 0
        if n:
            word = _TABLE_WORDS.get(table.name, table.name.replace("_", " "))
            out.append(f"{n} {word}" if not word.startswith("a ") else word)
    return out


def purge_project_work(db: Session, project: PmProject, user: User) -> list[str]:
    """Remove everything Project Management keeps under the project. No commit, and no SharePoint call:
    returns the SharePoint paths of its live files, to delete with `delete_files_after_commit` only once
    the database delete is committed (a failed commit must not lose the files)."""
    from app.modules.projects import workflow as wf

    paths: list[str] = []
    for doc in db.query(PmProjectDocument).filter(PmProjectDocument.project_id == project.id, PmProjectDocument.is_deleted.is_(False)).all():
        if doc.sharepoint_path:
            paths.append(doc.sharepoint_path)
        wf.audit(db, project.id, user, "document_deleted", f"File '{doc.file_name}' deleted with the project by {wf.user_label(user)}.", subtab_key="documents")
    db.query(PmProjectDocument).filter(PmProjectDocument.project_id == project.id).delete(synchronize_session=False)
    task_ids = [i for (i,) in db.query(PmProjectTask.id).filter(PmProjectTask.project_id == project.id).all()]
    if task_ids:
        db.query(PmTaskUpdate).filter(PmTaskUpdate.task_id.in_(task_ids)).delete(synchronize_session=False)
        db.query(PmTaskTimeLog).filter(PmTaskTimeLog.task_id.in_(task_ids)).delete(synchronize_session=False)
        db.query(PmTaskSubtask).filter(PmTaskSubtask.task_id.in_(task_ids), PmTaskSubtask.parent_id.isnot(None)).delete(synchronize_session=False)
        db.query(PmTaskSubtask).filter(PmTaskSubtask.task_id.in_(task_ids)).delete(synchronize_session=False)
        db.query(PmProjectTask).filter(PmProjectTask.id.in_(task_ids)).delete(synchronize_session=False)
    ms_ids = [i for (i,) in db.query(PmProjectMilestone.id).filter(PmProjectMilestone.project_id == project.id).all()]
    if ms_ids:
        db.query(PmMilestoneMessage).filter(PmMilestoneMessage.milestone_id.in_(ms_ids)).delete(synchronize_session=False)
        db.query(PmProjectMilestone).filter(PmProjectMilestone.id.in_(ms_ids)).update(
            {PmProjectMilestone.depends_on_milestone_id: None}, synchronize_session=False)
        db.query(PmProjectMilestone).filter(PmProjectMilestone.id.in_(ms_ids)).delete(synchronize_session=False)
    db.flush()
    return paths


async def delete_files_after_commit(paths: list[str]) -> None:
    """SharePoint clean-up after the delete is committed; a failure leaves an orphan file, never lost data."""
    from app.core.config import settings
    from app.utils.sharepoint import delete_file_from_sharepoint

    if not settings.SHAREPOINT_SITE_ID:
        return
    for path in paths:
        try:
            await delete_file_from_sharepoint(settings.SHAREPOINT_SITE_ID, path)
        except Exception:
            import logging
            logging.getLogger(__name__).warning("SharePoint file %s of a deleted project could not be removed", path)


def own_post_lock(author_id: int | None, created_at: datetime | None, user: User, replied: bool) -> str | None:
    """None when `user` may still correct / remove their post; else the sentence why not (the lock an admin may override)."""
    if author_id != user.id:
        return "Only the person who wrote it can change or remove it."
    if replied:
        return "Someone has replied after it, so it is kept as written."
    # "Same day" is the Indian calendar day (a naive timestamp is UTC, as stored).
    if created_at is not None and ist_date(created_at) != today_ist():
        return "It was written on an earlier day, so it is kept as written."
    return None
