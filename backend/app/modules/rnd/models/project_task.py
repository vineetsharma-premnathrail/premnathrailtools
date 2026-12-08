from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, SmallInteger, String, Text, false
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin

RND_PROJECT_TASK_STATUSES = ("open", "submitted", "closed", "cancelled")


class RndProjectTask(Base, TimestampMixin):
    """Work a project lead hands to a project team member — same flow as the
    requirement tasks (requirement_work.py): lead creates → assignee works and
    submits → lead closes or sends it back. The assignee of an open task can
    create sub-tasks for the project team; the creator of any task can edit it. Files are RndDocument rows with
    task_id set (task_doc_role "brief" = lead's, "work" = assignee's)."""

    __tablename__ = "rnd_project_tasks"
    __table_args__ = (
        CheckConstraint("progress_percent BETWEEN 0 AND 100", name="ck_rnd_proj_task_progress"),
        # Exactly one parent: a Prototype / Research project, a Project Management project or
        # (since 2026-11-17) a past machine of All Projects (erp_projects, not linked to a project).
        CheckConstraint(
            "(CASE WHEN project_id IS NULL THEN 0 ELSE 1 END + CASE WHEN pm_project_id IS NULL THEN 0 ELSE 1 END"
            " + CASE WHEN machine_id IS NULL THEN 0 ELSE 1 END) = 1",
            name="ck_rnd_proj_task_one_parent",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Parent = a Prototype / Research project (project_id) or, since 2026-11-03, a Project
    # Management "All Projects" project (pm_project_id) — R&D work on a customer project,
    # given from R&D › R&D Tasks. Exactly one of the two is set.
    project_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("rnd_projects.id"), index=True, nullable=True)
    pm_project_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("pm_projects.id"), index=True, nullable=True)
    # A past machine shown in All Projects (owner 2026-11-17: every project is pickable).
    machine_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("erp_projects.id"), index=True, nullable=True)
    # Sub-task: the parent's assignee split their work and handed this part on.
    # The sub-task's creator reviews it, like a lead reviews a top-level task.
    parent_task_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("rnd_project_tasks.id", ondelete="CASCADE"), index=True, nullable=True)
    # Sub-task only: the person who split the task let its assignee see the main task's
    # details (name, description, dates, priority) read-only. Off = they see only the sub-task.
    share_main_details: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=false())
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    created_by_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    original_due_date: Mapped[date] = mapped_column(Date, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="open", server_default="open")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Planning fields (services/task_fields.py): priority, start date, the
    # assignee's work status while open, and the checklist (definition of done).
    priority: Mapped[str] = mapped_column(String(10), nullable=False, default="standard", server_default="standard")  # standard | urgent
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    work_status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_started", server_default="not_started")
    checklist: Mapped[list | None] = mapped_column(JSON, nullable=True)
    # 0-100. Typed by the assignee; read-only (computed from the ticked steps) when a checklist exists.
    progress_percent: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0, server_default="0")


class RndProjectTaskEvent(Base):
    """History line on a project task (created / extended / submitted / closed / reopened / cancelled)."""

    __tablename__ = "rnd_project_task_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(Integer, ForeignKey("rnd_project_tasks.id", ondelete="CASCADE"), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    remarks: Mapped[str | None] = mapped_column(Text, nullable=True)
    old_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    new_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
