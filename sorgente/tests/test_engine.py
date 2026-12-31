from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

from vigila.config import ConfigError, load_config, parse_config
from vigila.db import Database
from vigila.engine import Engine
from vigila.models import Status

from helpers import make_msg

ROOT = Path(__file__).resolve().parent.parent

CONFIG = {
    "language": "it",
    "timezone": "Europe/Rome",
    "mailboxes": [
        {"name": "mb1", "host": "imap.a", "username": "a@x", "password": "p"},
        {"name": "mb2", "host": "imap.b", "username": "b@x", "password": "p"},
    ],
    "notifications": {"channels": [], "remind_every_hours": 12, "warning_digest_time": None},
    "clients": [
        {"name": "Studio Rossi", "jobs": [{
            "name": "Server", "software": "veeam",
            "match": {"senders": ["veeam@rossi.example", "*@backup.rossi.example"],
                      "subject_contains": ["Backup giornaliero"]},
            "schedule": {"days": "daily", "deadline": "07:00", "tolerance_minutes": 30},
        }]},
        {"name": "Officina Verdi", "jobs": [{
            "name": "NAS", "match": {"senders": ["nas@verdi.example"], "mailboxes": ["mb2"]},
            "schedule": {"days": "weekdays", "deadline": "07:00"},
        }]},
    ],
}

ROME = timezone(timedelta(hours=1))


class Clock:
    def __init__(self, dt):
        self.now = dt

    def __call__(self):
        return self.now


def build(clock, inbox=None):
    sent = []
    cfg = parse_config(CONFIG)

    def fetcher(mb, state):
        for i, m in enumerate((inbox or {}).get(mb.name, [])):
            yield "INBOX", 1, i + 1 + state.get("INBOX", (1, 0))[1], m
        (inbox or {})[mb.name] = []

    eng = Engine(cfg, Database(":memory:"), fetcher=fetcher,
                 notifier=lambda channels, alert: sent.append(alert) or [], clock=clock)
    return eng, sent


def test_example_config_loads(monkeypatch):
    monkeypatch.setenv("VIGILA_MAILBOX1_PASSWORD", "x")
    monkeypatch.setenv("VIGILA_SMTP_PASSWORD", "x")
    cfg = load_config(ROOT / "config.example.yaml")
    assert len(cfg.jobs) == 3 and cfg.mailboxes[0].name == "backup-principale"


def test_config_errors():
    bad = yaml.safe_load(yaml.safe_dump(CONFIG))
    bad["clients"][0]["jobs"][0]["match"] = {}
    with pytest.raises(ConfigError):
        parse_config(bad)


def test_multiple_senders_and_mailboxes():
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))  # Monday
    inbox = {
        "mb1": [make_msg("ops@backup.rossi.example", "[Success] Backup giornaliero (1 VMs)", "Veeam",
                         date=clock.now - timedelta(hours=1), mailbox="mb1", msgid="<a@1>")],
        "mb2": [make_msg("nas@verdi.example", "Backup task completed", "Hyper Backup done",
                         date=clock.now - timedelta(hours=1), mailbox="mb2", msgid="<b@1>")],
    }
    eng, _ = build(clock, inbox)
    eng.run_once()
    states = {v.job.key: v.status for v in eng.views()}
    assert states == {"studio-rossi/server": Status.OK, "officina-verdi/nas": Status.OK}
    # a NAS mail in the wrong mailbox is not assigned
    eng.ingest(make_msg("nas@verdi.example", "Backup task completed", "x", mailbox="mb1", msgid="<c@1>"))
    assert len(eng.db.unmatched()) == 1


def only_rossi(eng, sent):
    """Ignore the NAS job, which (correctly) goes missing in these scenarios."""
    eng.config.jobs = [j for j in eng.config.jobs if j.key == "studio-rossi/server"]


def test_failed_then_resolved_and_duplicates():
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))
    eng, sent = build(clock)
    only_rossi(eng, sent)
    eng.evaluate()  # first run: job created, nothing expected yet
    fail = make_msg("veeam@rossi.example", "[Failed] Backup giornaliero (1 VMs) 1 failed",
                    "Veeam\nError: repository full", date=clock.now, msgid="<f@1>")
    eng.ingest(fail)
    assert eng.ingest(fail) is None  # same Message-ID from a second mailbox
    eng.evaluate()
    assert [a.kind for a in sent] == ["failed"]
    assert "repository full" in " ".join(sent[0].lines)
    eng.evaluate()
    assert len(sent) == 1  # no duplicate alert
    clock.now += timedelta(hours=13)
    eng.evaluate()
    assert sent[-1].kind == "failed" and sent[-1].title.startswith("Promemoria")
    eng.ingest(make_msg("veeam@rossi.example", "[Success] Backup giornaliero (1 VMs)", "Veeam",
                        date=clock.now, msgid="<s@1>"))
    eng.evaluate()
    assert sent[-1].kind == "resolved"


def test_missing_mail_alert():
    clock = Clock(datetime(2026, 12, 13, 12, 0, tzinfo=ROME))  # Sunday noon: job created
    eng, sent = build(clock)
    eng.ingest(make_msg("veeam@rossi.example", "[Success] Backup giornaliero (1 VMs)", "Veeam",
                        date=datetime(2026, 12, 13, 2, 0, tzinfo=ROME), msgid="<s@0>"))
    eng.evaluate()
    clock.now = datetime(2026, 12, 14, 7, 20, tzinfo=ROME)  # inside tolerance
    eng.evaluate()
    assert sent == []
    clock.now = datetime(2026, 12, 14, 7, 31, tzinfo=ROME)
    eng.evaluate()
    kinds = {(a.kind, a.job_key) for a in sent}
    assert ("missing", "studio-rossi/server") in kinds
    assert ("missing", "officina-verdi/nas") in kinds  # weekday job, never received


def test_ack_and_mute_stop_reminders():
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))
    eng, sent = build(clock)
    only_rossi(eng, sent)
    eng.evaluate()
    eng.ingest(make_msg("veeam@rossi.example", "[Failed] Backup giornaliero (1 VMs)", "Veeam", date=clock.now))
    eng.evaluate()
    eng.ack("studio-rossi/server")
    clock.now += timedelta(hours=20)
    eng.evaluate()
    assert [a.kind for a in sent] == ["failed"]


def test_warning_digest():
    cfg = yaml.safe_load(yaml.safe_dump(CONFIG))
    cfg["notifications"]["warning_digest_time"] = "08:30"
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))
    sent = []
    eng = Engine(parse_config(cfg), Database(":memory:"), fetcher=lambda mb, s: iter(()),
                 notifier=lambda c, a: sent.append(a) or [], clock=clock)
    only_rossi(eng, sent)
    eng.evaluate()
    eng.ingest(make_msg("veeam@rossi.example", "[Warning] Backup giornaliero (1 VMs)", "Veeam\nWarning: low space",
                        date=clock.now))
    eng.evaluate()
    assert sent == []
    clock.now = datetime(2026, 12, 14, 8, 31, tzinfo=ROME)
    eng.evaluate()
    assert [a.kind for a in sent] == ["digest"]
    eng.evaluate()
    assert len(sent) == 1


def test_unmatched_failure_alert():
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))
    eng, sent = build(clock)
    eng.ingest(make_msg("unknown@client.example", "Backup failed on PC-07", "error", date=clock.now))
    assert [a.kind for a in sent] == ["unmatched"]
