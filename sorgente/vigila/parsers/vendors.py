"""Parsers for the most common backup software.

Each parser only needs to: recognise its mails (`detect`) and read the status,
the job name and a short summary (`parse`). Anything it can't read falls back
to the keyword engine in base.py.
"""
from __future__ import annotations

import re

from ..models import MailMessage, ParseResult, Status
from .base import Parser, keyword_status


def _field(body: str, *labels: str) -> str | None:
    for label in labels:
        m = re.search(rf"^\s*{label}\s*[:\t]\s*(.+?)\s*$", body, re.I | re.M)
        if m:
            return m.group(1).strip()
    return None


class VeeamParser(Parser):
    """Veeam Backup & Replication, Veeam Agent (Windows/Linux/Mac), Veeam for M365.

    Subject: "[Success] Job name (3 VMs)", "[Warning] Job (2 machines) 1 warning",
    "[Failed] Job (1 VMs) 1 failed".
    """

    name = "veeam"
    label = "Veeam"
    SUBJECT = re.compile(r"^\s*\[(success|warning|failed|error)\]\s*(.+?)(?:\s*\((\d+)\s+[^)]*\))?(?:\s+\d+\s+\w+)*\s*$", re.I)

    def detect(self, msg: MailMessage) -> bool:
        if not self.SUBJECT.match(msg.subject):
            return False
        return "veeam" in (msg.sender + msg.subject + msg.body).lower()

    def parse(self, msg: MailMessage) -> ParseResult:
        m = self.SUBJECT.match(msg.subject)
        word = m.group(1).lower() if m else ""
        status = {"success": Status.OK, "warning": Status.WARNING, "failed": Status.FAILED, "error": Status.FAILED}.get(
            word, keyword_status(msg.subject, msg.body))
        job = m.group(2).strip() if m else None
        details = {}
        for key, labels in {
            "start": ("Start time",), "end": ("End time",), "duration": ("Duration",),
            "total_size": ("Total size",), "processed": ("Processed",), "transferred": ("Transferred",),
        }.items():
            v = _field(msg.body, *labels)
            if v:
                details[key] = v
        summary = ""
        if status != Status.OK:
            err = re.search(r"(?:Error|Warning)\s*:\s*(.+)", msg.body)
            summary = err.group(1).strip()[:300] if err else self.problem_summary(msg.body, status)
        return ParseResult("veeam", status, job_name=job, summary=summary, details=details)


class AcronisParser(Parser):
    name = "acronis"
    label = "Acronis"

    def detect(self, msg: MailMessage) -> bool:
        return "acronis" in (msg.sender + msg.subject + msg.body[:2000]).lower()

    def parse(self, msg: MailMessage) -> ParseResult:
        text = msg.subject.lower()
        if re.search(r"succeeded with warnings|completed with warnings|with warning", text):
            status = Status.WARNING
        else:
            status = keyword_status(msg.subject, msg.body)
        plan = _field(msg.body, "Plan", "Protection plan", "Backup plan", "Piano", "Piano di protezione", "Task")
        host = _field(msg.body, "Machine", "Device", "Workload", "Computer", "Macchina", "Dispositivo")
        return ParseResult("acronis", status, job_name=plan, host=host, summary=self.problem_summary(msg.body, status))


class SynologyParser(Parser):
    """Hyper Backup, Active Backup for Business, USB Copy, Snapshot Replication."""

    name = "synology"
    label = "Synology"

    def detect(self, msg: MailMessage) -> bool:
        blob = (msg.sender + msg.subject + msg.body[:2000]).lower()
        return "synology" in blob or "hyper backup" in blob or "active backup" in blob or "diskstation" in blob

    def parse(self, msg: MailMessage) -> ParseResult:
        text = (msg.subject + "\n" + msg.body).lower()
        if "partially completed" in text or "parzialmente" in text:
            status = Status.WARNING
        else:
            status = keyword_status(msg.subject, msg.body)
        m = re.search(r"(?:backup task|task|attività di backup|attività)\s+[\"“«]?([^\"”»\n]+?)[\"”»]?\s+(?:on|has|was|is|completed|failed|su|è)\b",
                      msg.subject + "\n" + msg.body, re.I)
        host = None
        hm = re.match(r"^\s*\[([^\]]+)\]", msg.subject)
        if hm:
            host = hm.group(1)
        return ParseResult("synology", status, job_name=m.group(1).strip() if m else None, host=host,
                           summary=self.problem_summary(msg.body, status))


class ProxmoxParser(Parser):
    """vzdump notifications: "vzdump backup status (pve01): backup successful"."""

    name = "proxmox"
    label = "Proxmox"

    def detect(self, msg: MailMessage) -> bool:
        return "vzdump" in msg.subject.lower() or "proxmox" in (msg.sender + msg.subject).lower()

    def parse(self, msg: MailMessage) -> ParseResult:
        m = re.search(r"\(([^)]+)\)", msg.subject)
        status = keyword_status(msg.subject, msg.body)
        return ParseResult("proxmox", status, host=m.group(1) if m else None, job_name="vzdump",
                           summary=self.problem_summary(msg.body, status))


class DuplicatiParser(Parser):
    name = "duplicati"
    label = "Duplicati"
    RESULTS = {"success": Status.OK, "warning": Status.WARNING, "error": Status.FAILED, "fatal": Status.FAILED}

    def detect(self, msg: MailMessage) -> bool:
        return "duplicati" in (msg.subject + msg.sender).lower() or bool(re.search(r"^ParsedResult\s*:", msg.body, re.M))

    def parse(self, msg: MailMessage) -> ParseResult:
        r = _field(msg.body, "ParsedResult")
        status = self.RESULTS.get((r or "").lower(), keyword_status(msg.subject, msg.body))
        m = re.search(r"report for\s+(.+)$", msg.subject, re.I)
        return ParseResult("duplicati", status, job_name=m.group(1).strip() if m else None,
                           summary=self.problem_summary(msg.body, status))


class WindowsServerBackupParser(Parser):
    """Windows Server Backup / wbadmin output sent by a scheduled task."""

    name = "wsb"
    label = "Windows Server Backup"

    def detect(self, msg: MailMessage) -> bool:
        blob = (msg.subject + msg.body[:3000]).lower()
        return "windows server backup" in blob or "wbadmin" in blob or "backup di windows server" in blob

    def parse(self, msg: MailMessage) -> ParseResult:
        status = keyword_status(msg.subject, msg.body)
        host = _field(msg.body, "Computer", "Server", "Host")
        return ParseResult("wsb", status, host=host, job_name="Windows Server Backup",
                           summary=self.problem_summary(msg.body, status))


class GenericParser(Parser):
    """Fallback: keywords in subject and body. Works for scripts (robocopy,
    rsync, restic, borg, Time Machine reports, Cobian, Macrium, ...)."""

    name = "generic"
    label = "Generica"

    def detect(self, msg: MailMessage) -> bool:
        return True

    def parse(self, msg: MailMessage, rules=None) -> ParseResult:
        status = keyword_status(
            msg.subject, msg.body,
            rules.failed if rules else None, rules.warning if rules else None, rules.ok if rules else None,
        )
        return ParseResult("generic", status, summary=self.problem_summary(msg.body, status))
