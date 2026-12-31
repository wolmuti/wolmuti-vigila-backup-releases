"""The monitoring loop: read mail, parse, match, compute states, alert."""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterable

from . import errors, wolmuti
from .config import MICROSOFT, Config, Job, Mailbox
from .db import Database, from_iso, iso, now_utc
from .i18n import fmt_when, t
from .mail import imap_reader, microsoft
from .matching import match_job
from .models import MailMessage, ParseResult, Status
from .notify import Alert, dispatch, wants
from .parsers import parse_message
from .schedule import is_missing, next_deadline

log = logging.getLogger(__name__)

# a mailbox may fail for a moment: the alert starts when it has not been read for this long
MAILBOX_DELAY = timedelta(minutes=30)


@dataclass
class JobView:
    """Everything the UI and the alerts need to know about a job right now."""

    job: Job
    status: Status
    last_report: dict | None
    expected_by: datetime | None
    next_expected: datetime | None
    since: datetime | None
    acked: bool
    muted_until: datetime | None


class Engine:
    def __init__(self, config: Config, db: Database,
                 fetcher: Callable | None = None, notifier: Callable | None = None,
                 clock: Callable[[], datetime] = now_utc):
        self.config = config
        self.db = db
        self.accounts = microsoft.Accounts(db, self._folder)
        self.fetcher = fetcher or self._fetch
        self.notifier = notifier or (lambda channels, alert: dispatch(channels, alert, self.lang))
        self.clock = clock
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._stop = threading.Event()

    # ------------------------------------------------------------------ helpers
    @property
    def lang(self) -> str:
        return self.config.language

    def _folder(self) -> Path:
        """Where the key that encrypts passwords and accesses is."""
        return self.config.source.parent if self.config.source else Path(".")

    def _fetch(self, mb: Mailbox, state: dict):
        if mb.kind == MICROSOFT:
            return microsoft.fetch_new(mb, state, self.accounts, self.db.has_message)
        return imap_reader.fetch_new(mb, state)

    def _link(self, job_key: str | None = None) -> str | None:
        base = self.config.web.public_url
        if not base:
            return None
        return f"{base}/jobs/{job_key}" if job_key else base

    def _created(self, job: Job) -> datetime:
        key = f"job_created:{job.key}"
        value = self.db.get_meta(key)
        if value:
            return from_iso(value)
        now = self.clock()
        self.db.set_meta(key, iso(now))
        return now

    # ------------------------------------------------------------------ ingest
    def ingest(self, msg: MailMessage) -> int | None:
        """Parse and store one mail. Returns the report id (None if duplicate)."""
        if self.db.has_message(msg.message_id):
            return None
        parsed = parse_message(msg)
        job = match_job(self.config.jobs, msg, parsed)
        if job and (job.software or job.rules.failed or job.rules.warning or job.rules.ok):
            parsed = parse_message(msg, software=job.match.software or job.software or None, rules=job.rules)
        report_id = self.db.add_report(msg, parsed, job.key if job else None)
        if report_id and job is None and parsed.status == Status.FAILED and self.config.notifications.notify_unmatched_failures:
            self._send(Alert(
                kind="unmatched",
                title=t(self.lang, "alert.unmatched.title"),
                lines=[msg.subject, t(self.lang, "alert.from", sender=msg.sender), parsed.summary][: 3 if parsed.summary else 2],
                link=self._link(), link_label=t(self.lang, "alert.open"),
            ))
        return report_id

    def poll_mailboxes(self) -> dict[str, dict]:
        """Read every mailbox. Returns {mailbox: error} for the ones that failed."""
        failed: dict[str, dict] = {}
        for mb in self.config.mailboxes:
            state = self.db.mail_state(mb.name)
            last: dict[str, tuple[int, int]] = {}
            try:
                for folder, uidvalidity, uid, msg in self.fetcher(mb, state):
                    try:
                        self.ingest(msg)
                    except Exception:  # noqa: BLE001
                        log.exception("cannot process mail %s", msg.message_id)
                    prev = last.get(folder, (uidvalidity, 0))
                    last[folder] = (uidvalidity, max(prev[1], uid))
            except Exception as exc:  # noqa: BLE001
                log.error("mailbox %s: %s (%s)", mb.name, exc, errors.kind_of(exc))
                failed[mb.name] = errors.pack(exc)
            for folder, (uv, uid) in last.items():
                self.db.save_mail_state(mb.name, folder, uv, uid)
        self.db.set_meta("mailbox_errors", failed)
        return failed

    # ------------------------------------------------------------------ state
    def view(self, job: Job, now: datetime | None = None) -> JobView:
        now = now or self.clock()
        last = self.db.last_report(job.key)
        last_received = from_iso(last["received_at"]) if last else None
        status = Status(last["status"]) if last else Status.UNKNOWN
        expected_by = None
        nxt = None
        if job.schedule:
            missing, expected_by = is_missing(job.schedule, self.config.timezone, now, last_received, self._created(job))
            if missing:
                status = Status.MISSING
            nxt = next_deadline(job.schedule, self.config.timezone, now)
            if job.schedule.every_hours and last_received:
                nxt = last_received + timedelta(hours=job.schedule.every_hours)
        st = self.db.job_state(job.key)
        return JobView(
            job=job, status=status, last_report=dict(last) if last else None,
            expected_by=expected_by, next_expected=nxt,
            since=from_iso(st["since"]) if st else None,
            acked=bool(st and st["acked_at"] and st["status"] == status.value),
            muted_until=from_iso(st["muted_until"]) if st and st["muted_until"] else None,
        )

    def views(self) -> list[JobView]:
        now = self.clock()
        return [self.view(j, now) for j in self.config.jobs if j.enabled]

    def _alert_for(self, v: JobView, reminder: bool = False) -> Alert:
        job, lang, tz = v.job, self.lang, self.config.timezone
        kind = v.status.value
        title = t(lang, f"alert.{kind}.title")
        if reminder:
            title = f"{t(lang, 'alert.reminder')}: {title}"
        lines = [f"{job.client} · {job.name}"]
        machine = " · ".join(x for x in (job.host, job.software) if x)
        if machine:
            lines.append(machine)
        rep = v.last_report
        if v.status == Status.MISSING:
            last = fmt_when(lang, from_iso(rep["received_at"]) if rep else None, tz, self.clock())
            lines.append(t(lang, "alert.missing.body", when=fmt_when(lang, v.expected_by, tz, self.clock()), last=last))
        elif rep:
            if rep.get("summary"):
                lines.append(rep["summary"])
            lines.append(rep["subject"])
        return Alert(kind=kind, title=title, lines=lines, link=self._link(job.key),
                     link_label=t(lang, "alert.open"), job_key=job.key)

    def _send(self, alert: Alert) -> None:
        problems = self.notifier(self.config.notifications.channels, alert)
        what = alert.title if alert.job_key or not alert.lines else f"{alert.title}: {alert.lines[0]}"
        heard = any(wants(ch, alert.kind) for ch in self.config.notifications.channels)
        self.db.log_event(alert.job_key, alert.kind, what, self.clock(), "; ".join(problems) if heard else "-")

    def evaluate(self) -> list[Alert]:
        """Compare each job's state with the last one and send the alerts due."""
        now = self.clock()
        n = self.config.notifications
        sent: list[Alert] = []

        def send(a: Alert) -> None:
            self._send(a)
            sent.append(a)

        for v in self.views():
            key = v.job.key
            st = self.db.job_state(key)
            report_id = v.last_report["id"] if v.last_report else None
            prev = Status(st["status"]) if st else None
            muted = bool(v.muted_until and v.muted_until > now)

            if prev != v.status:
                self.db.set_state(key, v.status, now, report_id)
                if prev is None and v.status in (Status.OK, Status.UNKNOWN):
                    continue  # first run, nothing to say
                if muted:
                    continue
                if v.status in (Status.FAILED, Status.MISSING) or (
                        v.status == Status.WARNING and n.warning_digest_time is None):
                    send(self._alert_for(v))
                    self.db.mark_notified(key, report_id, now)
                elif v.status == Status.OK and prev and prev.is_problem and n.notify_resolved:
                    a = self._alert_for(v)
                    a.kind = "resolved"
                    a.title = t(self.lang, "alert.resolved.title")
                    a.lines = [a.lines[0], t(self.lang, "alert.resolved.body", status=t(self.lang, "status.ok"))]
                    send(a)
                    self.db.mark_notified(key, report_id, now)
                continue

            if report_id != (st["last_report_id"] if st else None):
                self.db.update_report_ref(key, report_id)
            if muted or v.acked or v.status not in (Status.FAILED, Status.MISSING, Status.WARNING):
                continue
            last_notified = from_iso(st["last_notified_at"]) if st and st["last_notified_at"] else None
            # a new failure report (e.g. failed again the next night) is a new alert
            if v.status == Status.FAILED and report_id and report_id != (st["notified_report_id"] if st else None):
                send(self._alert_for(v))
                self.db.mark_notified(key, report_id, now)
            elif v.status != Status.WARNING and n.remind_every_hours > 0 and last_notified and \
                    now - last_notified >= timedelta(hours=n.remind_every_hours):
                send(self._alert_for(v, reminder=True))
                self.db.mark_notified(key, report_id, now)

        sent += self._mailbox_alerts(now) + self._digest(now) + self._daily_report(now)
        self.db.set_meta("last_check", iso(now))
        return sent

    def _mailbox_alerts(self, now: datetime) -> list[Alert]:
        """Without mails nobody knows how the backups are: say it, even if no job has a deadline."""
        failed = self.db.get_meta("mailbox_errors", {}) or {}
        down = self.db.get_meta("mailbox_down", {}) or {}
        n, lang, sent = self.config.notifications, self.lang, []
        names = {m.name for m in self.config.mailboxes}
        for name in [x for x in down if x not in failed]:
            if down.pop(name)["notified"] and name in names and n.notify_resolved:
                sent.append(Alert(kind="mailbox_ok", title=t(lang, "alert.mailbox_ok.title"),
                                  lines=[name, t(lang, "alert.mailbox_ok.body")]))
        for name, error in failed.items():
            d = down.setdefault(name, {"since": iso(now), "notified": None})
            last = from_iso(d["notified"])
            if last is None:
                due = now - from_iso(d["since"]) >= MAILBOX_DELAY
            else:
                due = n.remind_every_hours > 0 and now - last >= timedelta(hours=n.remind_every_hours)
            if due:
                d["notified"] = iso(now)
                sent.append(Alert(kind="mailbox", title=t(lang, "alert.mailbox.title"), lines=[
                    name, errors.explain(lang, error),
                    t(lang, "alert.mailbox.body", when=fmt_when(lang, from_iso(d["since"]), self.config.timezone, now))]))
        self.db.set_meta("mailbox_down", down)
        for a in sent:
            a.link, a.link_label = self._link(), t(lang, "alert.open")
            self._send(a)
        return sent

    def _daily_report(self, now: datetime) -> list[Alert]:
        """Sent also when everything is fine: if it does not arrive, the program is not working."""
        at = self.config.notifications.daily_report_time
        local = now.astimezone(self.config.timezone)
        today = local.date().isoformat()
        if at is None or local.time() < at or self.db.get_meta("last_report") == today:
            return []
        self.db.set_meta("last_report", today)
        views = sorted(self.views(), key=lambda v: (-v.status.severity, v.job.client.lower(), v.job.name.lower()))
        if not views:
            return []
        counts = [f"{t(self.lang, 'status.' + s.value)}: {sum(v.status == s for v in views)}"
                  for s in (Status.FAILED, Status.MISSING, Status.WARNING, Status.OK, Status.UNKNOWN)
                  if any(v.status == s for v in views)]
        lines = [" · ".join(counts)]
        lines += [f"{t(self.lang, 'status.' + v.status.value)}: {v.job.client} · {v.job.name}" for v in views]
        a = Alert(kind="report", title=t(self.lang, "alert.report.title", n=len(views)), lines=lines,
                  link=self._link(), link_label=t(self.lang, "alert.open"))
        self._send(a)
        return [a]

    def _digest(self, now: datetime) -> list[Alert]:
        dt = self.config.notifications.warning_digest_time
        if dt is None:
            return []
        local = now.astimezone(self.config.timezone)
        today = local.date().isoformat()
        if local.time() < dt or self.db.get_meta("last_digest") == today:
            return []
        self.db.set_meta("last_digest", today)
        warn = [v for v in self.views() if v.status == Status.WARNING and not v.acked
                and not (v.muted_until and v.muted_until > now)]
        if not warn:
            return []
        lines = []
        for v in warn:
            detail = (v.last_report or {}).get("summary") or (v.last_report or {}).get("subject", "")
            lines.append(f"{v.job.client} · {v.job.name}: {detail}")
        a = Alert(kind="digest", title=t(self.lang, "alert.digest.title", n=len(warn)), lines=lines,
                  link=self._link(), link_label=t(self.lang, "alert.open"))
        self._send(a)
        return [a]

    # ------------------------------------------------------------------ actions
    def ack(self, job_key: str) -> None:
        if self.db.job_state(job_key):
            self.db.ack(job_key)

    def mute(self, job_key: str, hours: int | None = 24) -> None:
        if self.db.job_state(job_key) is None:
            v = self.view(self.config.job(job_key))
            self.db.set_state(job_key, v.status, self.clock(), None)
        self.db.mute(job_key, self.clock() + timedelta(hours=hours) if hours else None)

    def test_notification(self) -> list[str]:
        return self.notifier(self.config.notifications.channels, Alert(
            kind="test", title=t(self.lang, "alert.test.title"), lines=[t(self.lang, "alert.test.body")],
            link=self._link(), link_label=t(self.lang, "alert.open")))

    # ------------------------------------------------------------------ loop
    def run_once(self) -> None:
        with self._lock:
            self.poll_mailboxes()
            self.evaluate()

    def check_now(self) -> None:
        self._wake.set()

    @property
    def stopped(self) -> threading.Event:
        return self._stop

    def reload(self, config: Config) -> None:
        """Use a new configuration, link old unmatched mails to new jobs and check again."""
        self.config = config
        for r in self.db.unmatched(5000):
            msg = MailMessage(mailbox=r["mailbox"], uid="", message_id=r["message_id"], sender=r["sender"],
                              subject=r["subject"], received_at=from_iso(r["received_at"]), body=r["body"])
            parsed = ParseResult(software=r["software"], status=Status(r["status"]), job_name=r["job_name"],
                                 host=r["host"])
            job = match_job(config.jobs, msg, parsed)
            if job:
                parsed = parse_message(msg, software=job.match.software or job.software or None, rules=job.rules)
                self.db.assign(r["id"], job.key, parsed)
        self.check_now()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()

    def loop(self) -> None:
        while not self._stop.is_set():
            interval = max(1, self.config.poll_interval_minutes) * 60
            try:
                if wolmuti.accepted(self.db):
                    self.run_once()
            except Exception:  # noqa: BLE001
                log.exception("check failed")
            self._wake.wait(interval)
            self._wake.clear()


def ingest_all(engine: Engine, messages: Iterable[MailMessage]) -> None:
    for m in messages:
        engine.ingest(m)


def utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
