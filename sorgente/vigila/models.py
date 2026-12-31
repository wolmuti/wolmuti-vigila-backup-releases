"""Shared data types."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Status(str, Enum):
    OK = "ok"
    WARNING = "warning"
    FAILED = "failed"
    MISSING = "missing"
    UNKNOWN = "unknown"

    @property
    def severity(self) -> int:
        """Higher is worse. Used to sort and to decide alerts."""
        return {
            Status.OK: 0,
            Status.UNKNOWN: 1,
            Status.WARNING: 2,
            Status.MISSING: 3,
            Status.FAILED: 4,
        }[self]

    @property
    def is_problem(self) -> bool:
        return self in (Status.WARNING, Status.FAILED, Status.MISSING)


@dataclass
class MailMessage:
    """A mail as read from a mailbox, already decoded to plain text."""

    mailbox: str
    uid: str
    message_id: str
    sender: str
    subject: str
    received_at: datetime  # timezone-aware
    body: str
    to: list[str] = field(default_factory=list)


@dataclass
class ParseResult:
    """What a parser understood from a backup report mail."""

    software: str
    status: Status
    job_name: str | None = None
    host: str | None = None
    summary: str = ""
    details: dict = field(default_factory=dict)
