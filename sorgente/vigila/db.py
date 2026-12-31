"""SQLite storage. One file, no server to install."""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

from .models import MailMessage, ParseResult, Status

# Increase it when the format changes: the archive is copied before it is touched.
SCHEMA_VERSION = 1
SCHEMA = """
CREATE TABLE IF NOT EXISTS mail_state (
    mailbox TEXT NOT NULL,
    folder TEXT NOT NULL,
    uidvalidity INTEGER NOT NULL,
    last_uid INTEGER NOT NULL,
    PRIMARY KEY (mailbox, folder)
);
CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    message_id TEXT NOT NULL UNIQUE,
    mailbox TEXT NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    received_at TEXT NOT NULL,
    body TEXT NOT NULL,
    software TEXT NOT NULL,
    status TEXT NOT NULL,
    job_key TEXT,
    job_name TEXT,
    host TEXT,
    summary TEXT,
    details TEXT,
    processed_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_reports_job ON reports(job_key, received_at);
CREATE TABLE IF NOT EXISTS job_state (
    job_key TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    since TEXT NOT NULL,
    last_report_id INTEGER,
    notified_report_id INTEGER,
    last_notified_at TEXT,
    acked_at TEXT,
    muted_until TEXT
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    job_key TEXT,
    kind TEXT NOT NULL,
    message TEXT NOT NULL,
    delivery TEXT  -- '' sent, '-' shown only in the program, otherwise what went wrong; NULL not known
);
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(timezone.utc).isoformat() if dt else None


def from_iso(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


class Database:
    def __init__(self, path: Path | str):
        self.path = str(path)
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        version = self.conn.execute("PRAGMA user_version").fetchone()[0]
        if version < SCHEMA_VERSION:
            if self.conn.execute("SELECT 1 FROM sqlite_master WHERE name='reports'").fetchone():
                self._copy(version)
            self.conn.executescript(SCHEMA)
            if "delivery" not in [c[1] for c in self.conn.execute("PRAGMA table_info(events)")]:
                self.conn.execute("ALTER TABLE events ADD COLUMN delivery TEXT")
            self.conn.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            self.conn.commit()

    def _copy(self, version: int) -> None:
        path = Path(f"{self.path}.v{version}.bak")
        path.unlink(missing_ok=True)
        path.touch(mode=0o600)
        copy = sqlite3.connect(path)
        try:
            self.conn.backup(copy)
        finally:
            copy.close()

    # -- generic helpers -------------------------------------------------
    def _exec(self, sql: str, params=()) -> sqlite3.Cursor:
        with self._lock:
            cur = self.conn.execute(sql, params)
            self.conn.commit()
            return cur

    def _all(self, sql: str, params=()) -> list[sqlite3.Row]:
        with self._lock:
            return self.conn.execute(sql, params).fetchall()

    def _one(self, sql: str, params=()) -> sqlite3.Row | None:
        with self._lock:
            return self.conn.execute(sql, params).fetchone()

    # -- meta ------------------------------------------------------------
    def get_meta(self, key: str, default=None):
        row = self._one("SELECT value FROM meta WHERE key=?", (key,))
        return json.loads(row["value"]) if row else default

    def set_meta(self, key: str, value) -> None:
        self._exec("INSERT INTO meta(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                   (key, json.dumps(value)))

    # -- mailbox progress ------------------------------------------------
    def mail_state(self, mailbox: str) -> dict[str, tuple[int, int]]:
        rows = self._all("SELECT folder, uidvalidity, last_uid FROM mail_state WHERE mailbox=?", (mailbox,))
        return {r["folder"]: (r["uidvalidity"], r["last_uid"]) for r in rows}

    def save_mail_state(self, mailbox: str, folder: str, uidvalidity: int, last_uid: int) -> None:
        self._exec(
            "INSERT INTO mail_state VALUES(?,?,?,?) ON CONFLICT(mailbox,folder) DO UPDATE SET "
            "uidvalidity=excluded.uidvalidity, last_uid=MAX(CASE WHEN mail_state.uidvalidity=excluded.uidvalidity "
            "THEN mail_state.last_uid ELSE 0 END, excluded.last_uid)",
            (mailbox, folder, uidvalidity, last_uid),
        )

    # -- reports ---------------------------------------------------------
    def has_message(self, message_id: str) -> bool:
        return self._one("SELECT 1 FROM reports WHERE message_id=?", (message_id,)) is not None

    def add_report(self, msg: MailMessage, result: ParseResult, job_key: str | None) -> int | None:
        try:
            cur = self._exec(
                "INSERT INTO reports(message_id,mailbox,sender,subject,received_at,body,software,status,job_key,"
                "job_name,host,summary,details,processed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (msg.message_id, msg.mailbox, msg.sender, msg.subject, iso(msg.received_at), msg.body[:200_000],
                 result.software, result.status.value, job_key, result.job_name, result.host, result.summary,
                 json.dumps(result.details), iso(now_utc())),
            )
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return None  # same Message-ID already stored (e.g. mail in two mailboxes)

    def report(self, report_id: int) -> sqlite3.Row | None:
        return self._one("SELECT * FROM reports WHERE id=?", (report_id,))

    def last_report(self, job_key: str) -> sqlite3.Row | None:
        return self._one("SELECT * FROM reports WHERE job_key=? ORDER BY received_at DESC, id DESC LIMIT 1", (job_key,))

    def reports_for(self, job_key: str, limit: int = 30) -> list[sqlite3.Row]:
        return self._all("SELECT * FROM reports WHERE job_key=? ORDER BY received_at DESC, id DESC LIMIT ?",
                         (job_key, limit))

    def reports_since(self, job_key: str, since: datetime) -> list[sqlite3.Row]:
        return self._all("SELECT * FROM reports WHERE job_key=? AND received_at>? ORDER BY received_at DESC",
                         (job_key, iso(since)))

    def unmatched(self, limit: int = 100) -> list[sqlite3.Row]:
        return self._all("SELECT * FROM reports WHERE job_key IS NULL ORDER BY received_at DESC LIMIT ?", (limit,))

    def assign(self, report_id: int, job_key: str, result: ParseResult) -> None:
        self._exec("UPDATE reports SET job_key=?, software=?, status=?, job_name=?, host=?, summary=? WHERE id=?",
                   (job_key, result.software, result.status.value, result.job_name, result.host, result.summary,
                    report_id))

    def rename_job(self, old: str, new: str) -> None:
        """Keep the history when a job or its customer changes name."""
        self._exec("UPDATE reports SET job_key=? WHERE job_key=?", (new, old))
        self._exec("UPDATE events SET job_key=? WHERE job_key=?", (new, old))
        self._exec("UPDATE OR REPLACE job_state SET job_key=? WHERE job_key=?", (new, old))
        self._exec("UPDATE OR REPLACE meta SET key=? WHERE key=?", (f"job_created:{new}", f"job_created:{old}"))

    # -- job state -------------------------------------------------------
    def job_state(self, job_key: str) -> sqlite3.Row | None:
        return self._one("SELECT * FROM job_state WHERE job_key=?", (job_key,))

    def all_states(self) -> dict[str, sqlite3.Row]:
        return {r["job_key"]: r for r in self._all("SELECT * FROM job_state")}

    def set_state(self, job_key: str, status: Status, since: datetime, last_report_id: int | None) -> None:
        self._exec(
            "INSERT INTO job_state(job_key,status,since,last_report_id) VALUES(?,?,?,?) "
            "ON CONFLICT(job_key) DO UPDATE SET status=excluded.status, since=excluded.since, "
            "last_report_id=excluded.last_report_id, acked_at=CASE WHEN job_state.status=excluded.status "
            "THEN job_state.acked_at ELSE NULL END",
            (job_key, status.value, iso(since), last_report_id),
        )

    def update_report_ref(self, job_key: str, last_report_id: int | None) -> None:
        self._exec("UPDATE job_state SET last_report_id=? WHERE job_key=?", (last_report_id, job_key))

    def mark_notified(self, job_key: str, report_id: int | None, when: datetime) -> None:
        self._exec("UPDATE job_state SET last_notified_at=?, notified_report_id=? WHERE job_key=?",
                   (iso(when), report_id, job_key))

    def ack(self, job_key: str) -> None:
        self._exec("UPDATE job_state SET acked_at=? WHERE job_key=?", (iso(now_utc()), job_key))

    def mute(self, job_key: str, until: datetime | None) -> None:
        self._exec("UPDATE job_state SET muted_until=? WHERE job_key=?", (iso(until), job_key))

    # -- events ----------------------------------------------------------
    def log_event(self, job_key: str | None, kind: str, message: str, when: datetime | None = None,
                  delivery: str | None = None) -> None:
        self._exec("INSERT INTO events(ts,job_key,kind,message,delivery) VALUES(?,?,?,?,?)",
                   (iso(when or now_utc()), job_key, kind, message, delivery))

    def events(self, limit: int = 100, job_key: str | None = None) -> list[sqlite3.Row]:
        if job_key:
            return self._all("SELECT * FROM events WHERE job_key=? ORDER BY id DESC LIMIT ?", (job_key, limit))
        return self._all("SELECT * FROM events ORDER BY id DESC LIMIT ?", (limit,))

    def all_reports(self) -> list[sqlite3.Row]:
        return self._all("SELECT * FROM reports ORDER BY received_at")
