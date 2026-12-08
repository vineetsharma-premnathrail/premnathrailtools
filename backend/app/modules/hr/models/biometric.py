"""eSSL / ZKTeco biometric machines that push punches to the portal (ADMS "PUSH" protocol).

Phase 0 (owner, 2026-12-04): the receiver stores every request a machine sends,
exactly as received, so the real wire format of the office's eSSL MB20 machines
can be checked before the parser is written. Nothing here is ever deleted or
rewritten: later phases parse `hr_adms_requests` into punches and can re-run
over the whole history.

- HrBiometricDevice: one row per machine serial number, created the first time
  the machine connects (any network); HR approves it once, names it and sets the
  direction (in / out / both) in a later phase.
- HrAdmsRequest: the raw request log (handshakes, punch uploads, command
  results). Plain heartbeats are not logged row by row; they only update the
  machine's last-seen time.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin

DEVICE_DIRECTIONS = ("in", "out", "both")


class HrBiometricDevice(Base, TimestampMixin):
    __tablename__ = "hr_biometric_devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    serial_no: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    direction: Mapped[str] = mapped_column(String(10), default="both", server_default="both", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true", nullable=False)
    first_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    # INFO the machine reports on heartbeats (firmware, user/punch counts, LAN IP).
    last_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Upload pointer the machine sent with its last punch batch; returned on the
    # next handshake so a reconnecting machine continues instead of starting over.
    last_attlog_stamp: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # A machine is accepted from any network (owner, 2026-12-04: no office-IP list), so a
    # new serial number waits for HR's one-time Approve; until then its punches are kept
    # raw and only enter attendance after approval.
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # Connection test (HR "Check connection"): the portal queues an INFO command;
    # the machine picks it up on its next heartbeat and answers on /iclock/devicecmd.
    test_cmd_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    test_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    test_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    test_answered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    test_reply: Mapped[str | None] = mapped_column(Text, nullable=True)


class HrBiometricCode(Base, TimestampMixin):
    """Attendance ID: the User ID / PIN a person has on one machine (owner, 2026-12-08).

    The Employee ID is HR's own number and is NOT the machine code; every machine
    numbers its users itself, so one employee can be 45 on one machine and 112 on
    another. A punch is linked through (machine, code) only. Codes are stored
    upper-case and trimmed."""
    __tablename__ = "hr_biometric_codes"
    __table_args__ = (
        UniqueConstraint("device_id", "code", name="uq_hr_biometric_code_device_code"),
        UniqueConstraint("profile_id", "device_id", name="uq_hr_biometric_code_profile_device"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("hr_employee_profiles.id", ondelete="CASCADE"), index=True,
                                            nullable=False)
    device_id: Mapped[int] = mapped_column(ForeignKey("hr_biometric_devices.id", ondelete="CASCADE"), index=True,
                                           nullable=False)
    code: Mapped[str] = mapped_column(String(20), nullable=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class HrAdmsRequest(Base):
    __tablename__ = "hr_adms_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True,
                                                  nullable=False)
    serial_no: Mapped[str | None] = mapped_column(String(40), index=True, nullable=True)
    method: Mapped[str] = mapped_column(String(8), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(40), nullable=False)  # cdata / getrequest / devicecmd / registry
    table_name: Mapped[str | None] = mapped_column(String(30), index=True, nullable=True)  # ATTLOG, OPERLOG, ...
    query_string: Mapped[str | None] = mapped_column(Text, nullable=True)
    remote_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    content_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_bytes: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    line_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    reply: Mapped[str | None] = mapped_column(Text, nullable=True)
