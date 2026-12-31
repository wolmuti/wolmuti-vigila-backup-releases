"""Decide which configured job a backup mail belongs to."""
from __future__ import annotations

from .config import Job, sender_matches
from .models import MailMessage, ParseResult


def score(job: Job, msg: MailMessage, parsed: ParseResult) -> int:
    """Return how many rules of the job match, or -1 if any rule fails.

    Every rule written in the job's `match` block must be satisfied.
    """
    m = job.match
    if not job.enabled:
        return -1
    points = 0
    if m.mailboxes:
        if msg.mailbox not in m.mailboxes:
            return -1
    if m.senders:
        if not sender_matches(msg.sender, m.senders):
            return -1
        points += 1
    subject = msg.subject.lower()
    body = msg.body.lower()
    if m.subject_contains:
        if not any(s.lower() in subject for s in m.subject_contains):
            return -1
        points += 2
    if m.body_contains:
        if not any(s.lower() in body for s in m.body_contains):
            return -1
        points += 1
    if m.job_name:
        name = m.job_name.lower()
        if not ((parsed.job_name or "").lower() == name or name in subject):
            return -1
        points += 3
    if m.host:
        host = m.host.lower()
        if not ((parsed.host or "").lower() == host or host in subject or host in body):
            return -1
        points += 2
    if m.software and m.software.lower() != parsed.software and parsed.software != "generic":
        return -1
    return points


def match_job(jobs: list[Job], msg: MailMessage, parsed: ParseResult) -> Job | None:
    best, best_score = None, 0
    for job in jobs:
        s = score(job, msg, parsed)
        if s > best_score:
            best, best_score = job, s
    return best
