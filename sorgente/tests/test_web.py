from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from vigila import wolmuti
from vigila.config import parse_config
from vigila.db import Database
from vigila.engine import Engine
from vigila.web.app import create_app

from helpers import make_msg
from test_engine import CONFIG, Clock

ROME = timezone(timedelta(hours=1))


def client():
    clock = Clock(datetime(2026, 12, 14, 3, 0, tzinfo=ROME))
    eng = Engine(parse_config(CONFIG), Database(":memory:"), fetcher=lambda m, s: iter(()),
                 notifier=lambda c, a: [], clock=clock)
    eng.evaluate()
    eng.ingest(make_msg("veeam@rossi.example", "[Failed] Backup giornaliero (1 VMs)",
                        "Veeam\nError: repository full", date=clock.now))
    eng.ingest(make_msg("who@x.example", "Backup completed", "ok", date=clock.now))
    eng.evaluate()
    wolmuti.accept(eng.db, False)
    return TestClient(create_app(eng), base_url="http://localhost:8420"), eng


def test_pages_italian_and_english():
    c, _ = client()
    c.cookies.set("lang", "it")
    r = c.get("/")
    assert r.status_code == 200 and "Richiedono attenzione" in r.text and "repository full" in r.text
    r = c.get("/lang/en?next=/", follow_redirects=True)
    assert "Needs attention" in r.text
    for path in ("/jobs", "/jobs/studio-rossi/server", "/unmatched", "/settings", "/log", "/guide", "/guide/manual", "/guide/news"):
        assert c.get(path).status_code == 200, path
    assert "who@x.example" in c.get("/unmatched").text
    missing = c.get("/jobs/nope/nope")
    assert missing.status_code == 404 and "Your data are safe" in missing.text


def test_actions():
    c, eng = client()
    assert c.post("/jobs/studio-rossi/server/ack", follow_redirects=False).status_code == 303
    assert eng.view(eng.config.job("studio-rossi/server")).acked
    c.post("/jobs/studio-rossi/server/mute")
    assert eng.view(eng.config.job("studio-rossi/server")).muted_until is not None
    assert c.get("/lang/xx").status_code == 404
    assert c.get("/lang/it?next=//evil.example", follow_redirects=False).headers["location"] == "/"


def test_basic_auth():
    cfg = dict(CONFIG, web={"username": "admin", "password": "s3cret"})
    eng = Engine(parse_config(cfg), Database(":memory:"), fetcher=lambda m, s: iter(()), notifier=lambda c, a: [])
    wolmuti.accept(eng.db, False)
    c = TestClient(create_app(eng), base_url="http://localhost:8420")
    assert c.get("/").status_code == 401
    assert c.get("/", auth=("admin", "s3cret")).status_code == 200
