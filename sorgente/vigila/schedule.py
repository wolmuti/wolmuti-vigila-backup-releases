"""When is a backup mail expected, and is it late?"""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .config import DAY_NAMES, Schedule


def _deadline_on(day: datetime, sched: Schedule, tz: ZoneInfo) -> datetime:
    return datetime.combine(day.date(), sched.deadline, tzinfo=tz)


def scheduled_deadlines(sched: Schedule, tz: ZoneInfo, before: datetime, count: int = 2) -> list[datetime]:
    """The last `count` deadlines that are <= `before`, newest first."""
    out = []
    local = before.astimezone(tz)
    day = local
    for _ in range(15):
        if DAY_NAMES[day.weekday()] in sched.days:
            d = _deadline_on(day, sched, tz)
            if d <= local:
                out.append(d)
                if len(out) == count:
                    break
        day = day - timedelta(days=1)
    return out


def next_deadline(sched: Schedule, tz: ZoneInfo, after: datetime) -> datetime | None:
    if sched.every_hours:
        return None
    local = after.astimezone(tz)
    for i in range(8):
        day = local + timedelta(days=i)
        if DAY_NAMES[day.weekday()] in sched.days:
            d = _deadline_on(day, sched, tz)
            if d > local:
                return d
    return None


def is_missing(sched: Schedule, tz: ZoneInfo, now: datetime, last_received: datetime | None,
               created: datetime | None = None) -> tuple[bool, datetime | None]:
    """Return (missing, expected_by).

    A mail is missing when the last deadline (plus tolerance) has passed and no
    mail arrived after the deadline before it. A late mail resolves it.
    `created`: first time Vigila Backup saw the job; no alarms for deadlines before it.
    """
    tol = timedelta(minutes=sched.tolerance_minutes)
    if sched.every_hours:
        limit = timedelta(hours=sched.every_hours) + tol
        ref = last_received or created
        if ref is None:
            return False, None
        expected = ref + timedelta(hours=sched.every_hours)
        return now - ref > limit, expected
    deadlines = scheduled_deadlines(sched, tz, now - tol, count=2)
    if not deadlines:
        return False, None
    current = deadlines[0]
    window_start = deadlines[1] if len(deadlines) > 1 else current - timedelta(days=7)
    if created and created > current:
        return False, current
    if last_received and last_received > window_start:
        return False, current
    return True, current
