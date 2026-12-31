"""Configuration loading and validation (YAML)."""
from __future__ import annotations

import fnmatch
import os
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

from .i18n import LANGUAGES, system_language
from .secrets import SecretError, reveal

DAY_NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_ALIASES = {
    # italiano
    "lun": "mon", "mar": "tue", "mer": "wed", "gio": "thu", "ven": "fri", "sab": "sat", "dom": "sun",
}


MICROSOFT = "microsoft365"
LOOPBACK = ("127.0.0.1", "localhost", "::1")


class ConfigError(ValueError):
    pass


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


def _secret(raw: dict, key: str, where: str, required: bool = True) -> str | None:
    """Read `key` or `key_env` (name of an environment variable)."""
    if raw.get(key):
        return str(raw[key])
    env = raw.get(f"{key}_env")
    if env:
        value = os.environ.get(env)
        if value is None and required:
            raise ConfigError(f"{where}: environment variable {env} is not set")
        return value
    if required:
        raise ConfigError(f"{where}: missing '{key}' (or '{key}_env')")
    return None


def _as_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    return [str(v) for v in value]


def _parse_time(value, where: str) -> time:
    try:
        hh, mm = str(value).split(":")
        return time(int(hh), int(mm))
    except Exception as exc:  # noqa: BLE001
        raise ConfigError(f"{where}: invalid time '{value}', use HH:MM") from exc


@dataclass
class Mailbox:
    name: str
    host: str
    username: str
    password: str
    port: int = 993
    ssl: bool = True
    folders: list[str] = field(default_factory=lambda: ["INBOX"])
    initial_days: int = 7
    kind: str = "imap"          # imap | microsoft365
    # only for microsoft365: the access itself is not here, see mail/microsoft.py
    key: str = ""               # the access belongs to this mailbox, also if its name changes
    tenant: str = "organizations"
    client_id: str = ""
    shared: str = ""            # address of a shared mailbox, read by who signed in


@dataclass
class Schedule:
    days: list[str]          # subset of DAY_NAMES
    deadline: time           # mail expected before this local time
    tolerance_minutes: int = 30
    every_hours: int | None = None  # for jobs that run several times a day

    def describe(self) -> dict:
        return {
            "days": self.days,
            "deadline": self.deadline.strftime("%H:%M"),
            "tolerance": self.tolerance_minutes,
            "every_hours": self.every_hours,
        }


@dataclass
class Match:
    senders: list[str] = field(default_factory=list)          # glob patterns, e.g. *@cliente.it
    subject_contains: list[str] = field(default_factory=list)  # any of
    body_contains: list[str] = field(default_factory=list)     # any of
    job_name: str | None = None                               # job name reported by the software
    host: str | None = None                                   # host reported by the software
    mailboxes: list[str] = field(default_factory=list)        # restrict to these mailboxes
    software: str | None = None

    def is_empty(self) -> bool:
        return not (self.senders or self.subject_contains or self.body_contains or self.job_name or self.host)


@dataclass
class StatusRules:
    """Extra keywords for the generic parser, per job."""
    failed: list[str] = field(default_factory=list)
    warning: list[str] = field(default_factory=list)
    ok: list[str] = field(default_factory=list)


@dataclass
class Job:
    key: str
    client: str
    name: str
    host: str = ""
    os: str = ""
    software: str = ""
    match: Match = field(default_factory=Match)
    schedule: Schedule | None = None
    rules: StatusRules = field(default_factory=StatusRules)
    enabled: bool = True


@dataclass
class Channel:
    type: str      # email | telegram | teams
    name: str
    options: dict
    events: list[str]  # which statuses go to this channel


@dataclass
class Notifications:
    channels: list[Channel] = field(default_factory=list)
    remind_every_hours: int = 12
    notify_resolved: bool = True
    warning_digest_time: time | None = None
    notify_unmatched_failures: bool = True
    daily_report_time: time | None = None  # a summary every day, also when everything is fine


@dataclass
class Web:
    host: str = "127.0.0.1"
    port: int = 8420
    username: str | None = None
    password: str | None = None
    public_url: str | None = None  # link put in notifications, e.g. http://server:8420


@dataclass
class Config:
    language: str
    timezone: ZoneInfo
    poll_interval_minutes: int
    database: Path
    mailboxes: list[Mailbox]
    jobs: list[Job]
    notifications: Notifications
    web: Web
    source: Path | None = None

    def job(self, key: str) -> Job | None:
        return next((j for j in self.jobs if j.key == key), None)


def _parse_days(value, where: str) -> list[str]:
    if value in (None, "daily", "tutti", "every day", "ogni giorno"):
        return list(DAY_NAMES)
    if value in ("weekdays", "feriali", "lun-ven", "mon-fri"):
        return DAY_NAMES[:5]
    out = []
    for d in _as_list(value):
        d = d.strip().lower()[:3]
        d = DAY_ALIASES.get(d, d)
        if d not in DAY_NAMES:
            raise ConfigError(f"{where}: unknown day '{d}'")
        out.append(d)
    return out


def _parse_job(client: str, raw: dict, where: str) -> Job:
    if not raw.get("name"):
        raise ConfigError(f"{where}: job without 'name'")
    m = raw.get("match") or {}
    match = Match(
        senders=[s.lower() for s in _as_list(m.get("senders") or m.get("sender"))],
        subject_contains=_as_list(m.get("subject_contains")),
        body_contains=_as_list(m.get("body_contains")),
        job_name=m.get("job_name"),
        host=m.get("host"),
        mailboxes=_as_list(m.get("mailboxes")),
        software=m.get("software") or raw.get("software"),
    )
    if match.is_empty():
        raise ConfigError(f"{where}: job '{raw['name']}' needs at least one rule under 'match'")
    sched = None
    s = raw.get("schedule")
    if s:
        sched = Schedule(
            days=_parse_days(s.get("days"), where),
            deadline=_parse_time(s.get("deadline", "08:00"), where),
            tolerance_minutes=int(s.get("tolerance_minutes", 30)),
            every_hours=int(s["every_hours"]) if s.get("every_hours") else None,
        )
    r = raw.get("rules") or {}
    return Job(
        key=f"{slugify(client)}/{slugify(raw['name'])}",
        client=client,
        name=str(raw["name"]),
        host=str(raw.get("host", "")),
        os=str(raw.get("os", "")),
        software=str(raw.get("software", "")),
        match=match,
        schedule=sched,
        rules=StatusRules(_as_list(r.get("failed")), _as_list(r.get("warning")), _as_list(r.get("ok"))),
        enabled=bool(raw.get("enabled", True)),
    )


def _parse_microsoft(mb: dict, where: str) -> Mailbox:
    from .mail.microsoft import CLIENT_ID
    name = str(mb.get("name") or mb.get("shared") or mb.get("username") or "")
    client_id, tenant = str(mb.get("client_id") or CLIENT_ID), str(mb.get("tenant") or "organizations")
    if not name:
        raise ConfigError(f"{where}: missing 'name'")
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", client_id):
        raise ConfigError(f"{where}: missing or wrong 'client_id'")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", tenant):
        raise ConfigError(f"{where}: wrong 'tenant'")
    return Mailbox(
        name=name, host="", username=str(mb.get("username") or ""), password="", kind=MICROSOFT,  # nosec B106
        key=str(mb.get("key") or slugify(name)), tenant=tenant, client_id=client_id, shared=str(mb.get("shared") or ""),
        folders=_as_list(mb.get("folders") or mb.get("folder") or "INBOX"), initial_days=int(mb.get("initial_days", 7)))


def load_config(path: str | Path) -> Config:
    path = Path(path)
    if not path.exists():
        raise ConfigError(f"config file not found: {path}")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return parse_config(raw, base_dir=path.parent, source=path)


def parse_config(raw: dict, base_dir: Path = Path("."), source: Path | None = None) -> Config:
    try:
        raw = reveal(raw, Path(base_dir))
    except SecretError as exc:
        raise ConfigError(str(exc)) from exc
    language = str(raw.get("language") or system_language()).lower()
    if language not in LANGUAGES:
        raise ConfigError(f"language must be one of: {', '.join(LANGUAGES)}")
    try:
        tz = ZoneInfo(str(raw.get("timezone") or "Europe/Rome"))
    except (KeyError, ValueError, OSError) as exc:  # KeyError: ZoneInfoNotFoundError
        raise ConfigError(f"unknown timezone '{raw.get('timezone')}'") from exc

    mailboxes = []
    for i, mb in enumerate(raw.get("mailboxes") or []):
        where = f"mailboxes[{i}]"
        if mb.get("type", "imap") not in ("imap", MICROSOFT):
            raise ConfigError(f"{where}: type must be imap or {MICROSOFT}")
        if mb.get("type") == MICROSOFT:
            mailboxes.append(_parse_microsoft(mb, where))
            continue
        for k in ("host", "username"):
            if not mb.get(k):
                raise ConfigError(f"{where}: missing '{k}'")
        mailboxes.append(Mailbox(
            name=str(mb.get("name") or mb["username"]),
            host=mb["host"],
            username=mb["username"],
            password=_secret(mb, "password", where),
            port=int(mb.get("port", 993 if mb.get("ssl", True) else 143)),
            ssl=bool(mb.get("ssl", True)),
            folders=_as_list(mb.get("folders") or mb.get("folder") or "INBOX"),
            initial_days=int(mb.get("initial_days", 7)),
        ))
    names = [m.name for m in mailboxes]
    if len(names) != len(set(names)):
        raise ConfigError("mailboxes: names must be unique")

    jobs: list[Job] = []
    for ci, client in enumerate(raw.get("clients") or []):
        cname = client.get("name")
        if not cname:
            raise ConfigError(f"clients[{ci}]: missing 'name'")
        for ji, j in enumerate(client.get("jobs") or []):
            jobs.append(_parse_job(cname, j, f"clients[{ci}].jobs[{ji}]"))
    keys = [j.key for j in jobs]
    dup = {k for k in keys if keys.count(k) > 1}
    if dup:
        raise ConfigError(f"duplicate jobs: {', '.join(sorted(dup))}")

    n = raw.get("notifications") or {}
    channels = []
    for i, ch in enumerate(n.get("channels") or []):
        ctype = str(ch.get("type", "")).lower()
        if ctype not in ("email", "telegram", "teams"):
            raise ConfigError(f"notifications.channels[{i}]: type must be email, telegram or teams")
        opts = dict(ch)
        where = f"notifications.channels[{i}]"
        if ctype == "email":
            for k in ("smtp_host", "from", "to"):
                if not ch.get(k):
                    raise ConfigError(f"{where}: missing '{k}'")
            opts["password"] = _secret(ch, "password", where, required=False)
            opts["to"] = _as_list(ch["to"])
        elif ctype == "telegram":
            opts["bot_token"] = _secret(ch, "bot_token", where)
            if not ch.get("chat_id"):
                raise ConfigError(f"{where}: missing 'chat_id'")
        elif ctype == "teams":
            opts["webhook_url"] = _secret(ch, "webhook_url", where)
        channels.append(Channel(
            type=ctype,
            name=str(ch.get("name", ctype)),
            options=opts,
            events=_as_list(ch.get("events")) or ["failed", "missing", "warning", "resolved"],
        ))
    notifications = Notifications(
        channels=channels,
        remind_every_hours=int(n.get("remind_every_hours", 12)),
        notify_resolved=bool(n.get("notify_resolved", True)),
        warning_digest_time=_parse_time(n["warning_digest_time"], "notifications") if n.get("warning_digest_time") else None,
        notify_unmatched_failures=bool(n.get("notify_unmatched_failures", True)),
        daily_report_time=_parse_time(n["daily_report_time"], "notifications") if n.get("daily_report_time") else None,
    )

    w = raw.get("web") or {}
    web = Web(
        host=str(w.get("host", "127.0.0.1")),
        port=int(w.get("port", 8420)),
        username=w.get("username"),
        password=_secret(w, "password", "web", required=False),
        public_url=(str(w["public_url"]).rstrip("/") if w.get("public_url") else None),
    )
    if web.host not in LOOPBACK and not (web.username and web.password):
        raise ConfigError("web: username and password are required when host is not 127.0.0.1")

    db = Path(raw.get("database", "vigila.db"))
    if not db.is_absolute():
        db = base_dir / db

    return Config(
        language=language,
        timezone=tz,
        poll_interval_minutes=int(raw.get("poll_interval_minutes", 5)),
        database=db,
        mailboxes=mailboxes,
        jobs=jobs,
        notifications=notifications,
        web=web,
        source=source,
    )


def sender_matches(sender: str, patterns: list[str]) -> bool:
    sender = sender.lower()
    return any(fnmatch.fnmatch(sender, p) or p == sender for p in patterns)
