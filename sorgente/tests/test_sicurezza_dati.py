"""Password delle versioni precedenti, archivio, caselle che non si leggono, rapporto giornaliero."""
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from vigila import secrets
from vigila.config import parse_config
from vigila.db import Database
from vigila.engine import Engine
from vigila.errors import explain
from vigila.mail import imap_reader
from vigila.mail.imap_reader import ImapError

from helpers import make_msg
from test_engine import CONFIG, Clock


def test_passwords_saved_by_the_previous_version_are_readable(tmp_path):
    # chiave e testo cifrato di prova creati con cryptography.Fernet, usato fino alla 0.2.0
    (tmp_path / "vigila.key").write_bytes(b"7QQqFhkJ9By4cS6CTTUKya7YC0Sbi11flRJM5turShg=")
    old = ("enc:gAAAAABrNggjelZ4illTyz5qsNr1uxL7GYOBv9pvDkuLFiZ_UjpS2_J95SWK"
           "PmJyK7tWxTvaw-PNDVUVJZnMIcxUUFwOCTE4TQ==")
    assert secrets.reveal({"password": old}, tmp_path) == {"password": "prova così"}
    with pytest.raises(secrets.SecretError):
        secrets.reveal({"password": old[:-12] + "AAAAAAAAAA=="}, tmp_path)


def test_password_round_trip(tmp_path):
    for value in ("è lunga 16 byte!", "x y", "à" * 40):
        saved = secrets.protect(value, tmp_path)
        assert value not in saved and secrets.protect(value, tmp_path) != saved
        assert secrets.reveal(saved, tmp_path) == value


def test_archive_of_020_is_copied_and_updated(tmp_path):
    path = tmp_path / "vigila.db"
    Database(path).conn.close()
    con = sqlite3.connect(path)  # com'era nella 0.2.0
    con.executescript("DROP TABLE events; CREATE TABLE events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, "
                      "job_key TEXT, kind TEXT NOT NULL, message TEXT NOT NULL);"
                      "INSERT INTO events(ts,kind,message) VALUES('2026-12-27T10:00:00+00:00','test','vecchio');"
                      "PRAGMA user_version=0;")
    con.close()
    db = Database(path)
    db.log_event(None, "test", "nuovo", delivery="")
    assert [(e["message"], e["delivery"]) for e in db.events()] == [("nuovo", ""), ("vecchio", None)]
    copy = sqlite3.connect(f"{path}.v0.bak")
    assert copy.execute("SELECT message FROM events").fetchall() == [("vecchio",)]


def engine(clock, fetch=lambda m, s: iter(()), **notifications):
    raw = {**CONFIG, "language": "it", "notifications": {**CONFIG.get("notifications", {}), **notifications}}
    sent = []
    eng = Engine(parse_config(raw), Database(":memory:"), fetcher=fetch, notifier=lambda c, a: sent.append(a) or [],
                 clock=clock)
    return eng, sent


def test_unreadable_mailbox_is_reported_once_and_then_solved():
    clock, broken = Clock(datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)), [True]

    def fetch(mb, state):
        if broken[0]:
            raise ImapError("AUTHENTICATIONFAILED", "auth")
        return iter(())
    eng, sent = engine(clock, fetch)
    eng.run_once()
    assert not [a for a in sent if a.kind == "mailbox"]  # può essere un problema di un momento
    clock.now += timedelta(minutes=31)
    eng.run_once()
    eng.run_once()
    alerts = [a for a in sent if a.kind == "mailbox"]
    assert len(alerts) == len(eng.config.mailboxes) and "Controlla utente e password" in alerts[0].text()
    broken[0] = False
    eng.run_once()
    eng.run_once()
    assert len([a for a in sent if a.kind == "mailbox_ok"]) == len(eng.config.mailboxes)


def test_daily_report_arrives_once_a_day_even_if_all_is_well():
    clock = Clock(datetime(2026, 12, 14, 7, 0, tzinfo=timezone.utc))  # le 8 a Roma
    eng, sent = engine(clock, daily_report_time="09:00")
    eng.ingest(make_msg("veeam@rossi.example", "[Success] Backup giornaliero (1 VMs)", "ok", date=clock.now))
    eng.evaluate()
    assert not [a for a in sent if a.kind == "report"]
    for hours in (1, 1, 23):
        clock.now += timedelta(hours=hours)
        eng.evaluate()
    assert len([a for a in sent if a.kind == "report"]) == 2


def test_folder_names_with_accents():
    assert imap_reader._utf7("Attività & altro") == "Attivit&AOA- &- altro"


def test_errors_are_explained_in_every_language():
    texts = {explain(x, ImapError("NO", "auth")) for x in ("it", "en", "fr", "pt", "es")}
    assert len(texts) == 5 and all(x.endswith("(NO)") for x in texts)
