"""Policy wolmuti: condizioni al primo avvio, statistiche, assistenza, password, pagine di configurazione."""
import io
import json
import re
import sys
import zipfile
from datetime import timedelta
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from vigila import __version__, wolmuti
from vigila.config import ConfigError, load_config, parse_config
from vigila.db import Database, now_utc
from vigila.engine import Engine
from vigila.i18n import LANGUAGES
from vigila.mail import imap_reader
from vigila.store import ConfigStore, create_starter
from vigila.web import setup
from vigila.web.app import TERMS, create_app

from helpers import make_msg

MAILBOX = {"host": "imap.a.example", "port": "993", "ssl": "1", "username": "backup@a.example",
           "password": "pa55word!", "folders": "INBOX", "name": "Principale"}
JOB = {"client": "Studio Rossi", "name": "Server", "senders": "veeam@rossi.example", "when": "daily",
       "deadline": "07:00", "tolerance": "30", "enabled": "1"}


@pytest.fixture
def calls(monkeypatch):
    seen = []
    monkeypatch.setattr(wolmuti, "_call", lambda *a, **k: seen.append(a) or {})
    monkeypatch.setattr(setup, "test_connection", lambda mb: ["INBOX"])
    return seen


@pytest.fixture
def app(tmp_path, calls):
    path = tmp_path / "config.yaml"
    create_starter(path)
    cfg = load_config(path)
    eng = Engine(cfg, Database(cfg.database), fetcher=lambda m, s: iter(()), notifier=lambda c, a: [])
    quits = []
    client = TestClient(create_app(eng, ConfigStore(path), lambda: quits.append(1)),
                        base_url="http://localhost:8420", follow_redirects=False)
    client.eng, client.path, client.quits = eng, path, quits
    return client


def accept(c, **kw):
    return c.post("/welcome", data={"accept": "1", "clauses": "1", **kw})


# -- condizioni ---------------------------------------------------------------
def test_nothing_works_before_the_terms(app, calls):
    for path in ("/", "/jobs", "/settings", "/support", "/edit-job"):
        assert app.get(path).headers["location"] == "/welcome"
    assert app.post("/check").headers["location"] == "/welcome"
    page = app.get("/welcome", headers={"accept-language": "it-IT"}).text
    assert "LICENZA D'USO" in page.replace("&#39;", "'") and 'name="usage" value="1">' in page
    assert "END USER LICENSE" in app.get("/welcome", headers={"accept-language": "de"}).text
    wolmuti.tick(app.eng.db, "it")
    assert calls == []


def test_both_confirmations_are_needed(app):
    app.post("/welcome", data={"accept": "1"})
    app.post("/welcome", data={"clauses": "1"})
    assert not wolmuti.accepted(app.eng.db)
    accept(app, timezone="Europe/London")
    assert wolmuti.accepted(app.eng.db) and app.get("/").status_code == 200
    assert app.eng.config.timezone.key == "Europe/London"


def test_refusing_closes_the_program(app, calls):
    assert app.post("/welcome/refuse").status_code == 200
    assert app.quits and not calls and not wolmuti.accepted(app.eng.db)


def test_new_terms_must_be_accepted_again(app, monkeypatch):
    accept(app)
    monkeypatch.setattr(wolmuti, "TERMS_VERSION", wolmuti.TERMS_VERSION + 1)
    assert app.get("/").headers["location"] == "/welcome"


def test_name_and_beta_everywhere(app):
    accept(app)
    page = app.get("/").text
    assert "· Wolmuti Vigila Backup BETA</title>" in page and "by wolmuti" not in page


# -- statistiche --------------------------------------------------------------
def test_install_message_waits_and_can_be_turned_off(app, calls):
    accept(app)
    db, later = app.eng.db, now_utc() + timedelta(minutes=11)
    wolmuti.tick(db, "it")
    assert not [c for c in calls if c[1] == "/installazione"]
    wolmuti.tick(db, "it", later)
    wolmuti.tick(db, "it", later)
    sent = [c for c in calls if c[1] == "/installazione"]
    assert len(sent) == 1 and set(sent[0][2]) == {
        "app", "evento", "versione", "versione_precedente", "os", "arch", "lingua", "paese"}
    assert not [c for c in calls if c[1] == "/ping"]


def test_install_message_off(app, calls):
    accept(app)
    app.post("/settings/statistics", data={})
    wolmuti.tick(app.eng.db, "it", now_utc() + timedelta(minutes=11))
    assert not [c for c in calls if c[0] != "GET"]


def test_usage_needs_consent_and_is_deleted(app, calls):
    accept(app, usage="1")
    wolmuti.tick(app.eng.db, "it")
    ping = [c for c in calls if c[1] == "/ping"][0][2]
    assert ping["id"]
    app.post("/settings/statistics", data={"install": "1"})
    wolmuti.tick(app.eng.db, "it")
    assert ("DELETE", f"/ping?id={ping['id']}") in [c[:2] for c in calls]
    s = wolmuti.state(app.eng.db)
    assert not s["usage_id"] and not s["to_delete"]


def test_no_network_changes_nothing(app, monkeypatch):
    accept(app, usage="1")

    def down(*a, **k):
        raise OSError("no network")
    monkeypatch.setattr(wolmuti, "_call", down)
    wolmuti.tick(app.eng.db, "it", now_utc() + timedelta(minutes=11))
    assert wolmuti.state(app.eng.db)["last_version"] == ""
    assert app.get("/").status_code == 200
    assert app.post("/settings/update").status_code == 303


def test_versions(app, monkeypatch):
    k = wolmuti.version_key
    assert k("0.2.0") > k("0.2.0-beta.10") > k("0.2.0-beta.2") > k("0.1.9")
    assert k(__version__)
    monkeypatch.setattr(wolmuti, "_call", lambda *a, **kw: {"versione": "9.0.0", "pagina": "https://evil.example/x"})
    assert wolmuti.check_update(app.eng.db) == {"version": "9.0.0", "page": "https://wolmuti.com"}
    monkeypatch.setattr(wolmuti, "_call", lambda *a, **kw: {"error": "programma sconosciuto"})
    assert wolmuti.check_update(app.eng.db) is None


# -- assistenza ---------------------------------------------------------------
def test_support_log_only_if_chosen_and_without_passwords(app, calls):
    accept(app)
    app.post("/settings/mailbox/new", data=MAILBOX)
    logs = app.path.parent / "logs"
    logs.mkdir()
    (logs / "vigila.log").write_text("ERROR login pa55word! refused\n")
    page = app.get("/support").text
    assert 'name="log" value="1">' in page and "login *** refused" in page
    app.post("/support", data={"kind": "idea", "message": "Una bella idea"})
    app.post("/support", data={"kind": "problema", "message": "Non va nulla", "log": "1"})
    first, second = [c[2] for c in calls if c[1] == "/feedback"]
    assert "LOG" not in first["testo"] and "login *** refused" in second["testo"]
    assert app.post("/support", data={"message": "x"}).status_code == 400


# -- protezione della pagina locale -------------------------------------------
def test_other_sites_cannot_use_the_dashboard(app):
    accept(app)
    bad = {"origin": "https://evil.example"}
    assert app.post("/settings/mailbox/new", data=MAILBOX, headers=bad).status_code == 403
    assert app.post("/check", headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert app.get("/", headers={"host": "evil.example"}).status_code == 403
    assert app.post("/check", headers={"origin": "http://localhost:8420"}).status_code == 303
    assert app.get("/lang/it?next=/%5Cevil.example").headers["location"] == "/"
    assert app.post("/quit").status_code == 404  # installed as a service


def test_network_needs_a_password():
    with pytest.raises(ConfigError):
        parse_config({"web": {"host": "0.0.0.0"}})
    parse_config({"web": {"host": "0.0.0.0", "username": "a", "password": "b"}})


# -- configurazione dalle pagine ----------------------------------------------
def test_mailbox_password_encrypted(app):
    accept(app)
    assert "ok=1" in app.post("/settings/mailbox/new", data=MAILBOX).headers["location"]
    text = app.path.read_text()
    assert "pa55word!" not in text and "enc:" in text
    assert load_config(app.path).mailboxes[0].password == "pa55word!"
    if sys.platform != "win32":  # su Windows i permessi li dà l'installer alla cartella
        assert app.path.stat().st_mode & 0o077 == 0
    page = app.get("/settings/mailbox/0").text
    assert "pa55word!" not in page and "enc:" not in page
    # stesso server: la password resta; server diverso: va riscritta
    same = {**MAILBOX, "password": "", "original": "Principale", "folders": "INBOX\nBackup"}
    assert app.post("/settings/mailbox/0", data=same).status_code == 303
    assert app.eng.config.mailboxes[0].folders == ["INBOX", "Backup"]
    assert app.eng.config.mailboxes[0].password == "pa55word!"
    for change in ({"host": "imap.evil.example"}, {"ssl": ""}):
        assert app.post("/settings/mailbox/0", data={**same, **change}).status_code == 400
    assert app.post("/settings/mailbox/0", data={**same, "original": "Altra"}).status_code == 400
    app.post("/settings/mailbox/0", data={"original": "Principale", "delete": "1"})
    assert app.eng.config.mailboxes == []


def test_failed_login_is_shown(app, monkeypatch):
    accept(app)

    def refuse(mb):
        raise imap_reader.ImapError("AUTHENTICATIONFAILED")
    monkeypatch.setattr(setup, "test_connection", refuse)
    where = app.post("/settings/mailbox/new", data=MAILBOX).headers["location"]
    assert "ok=0" in where and "AUTHENTICATIONFAILED" in app.get(where).text


def test_channels(app):
    accept(app)
    ev = {"event_failed": "1", "event_missing": "1"}
    mail = {"type": "email", "smtp_host": "smtp.a.example", "security": "starttls", "from": "v@a.example",
            "to": "a@a.example, b@a.example", "username": "v", "password": "smtp-secret", **ev}
    for data in (mail, {"type": "telegram", "chat_id": "-100", "bot_token": "123:abc", **ev},
                 {"type": "teams", "webhook_url": "https://x.example/hook", **ev}):
        assert app.get(f"/settings/channel/new?type={data['type']}").status_code == 200
        assert app.post("/settings/channel/new", data=data).status_code == 303, data
    chans = app.eng.config.notifications.channels
    assert [c.type for c in chans] == ["email", "telegram", "teams"]
    assert chans[0].options["to"] == ["a@a.example", "b@a.example"] and chans[0].events == ["failed", "missing"]
    text = app.path.read_text()
    assert not any(s in text for s in ("smtp-secret", "123:abc", "x.example/hook"))
    assert "123:abc" not in app.get("/settings/channel/1").text
    assert app.post("/settings/channel/new", data={"type": "teams", "webhook_url": "http://x", **ev}).status_code == 400
    assert app.post("/settings/channel/new", data={**mail, "event_failed": "", "event_missing": ""}).status_code == 400


def test_job_from_unmatched_mail(app):
    accept(app)
    app.eng.ingest(make_msg("veeam@rossi.example", "[Failed] Backup giornaliero (1 VMs)", "Veeam\nError: full",
                            date=now_utc()))
    mail = app.eng.db.unmatched()[0]
    page = app.get(f"/edit-job?mail={mail['id']}").text
    assert "veeam@rossi.example" in page and "Backup giornaliero" in page
    assert app.post("/edit-job", data=JOB).headers["location"] == "/jobs/studio-rossi/server"
    assert app.eng.db.unmatched() == []
    job = app.eng.config.job("studio-rossi/server")
    assert app.eng.view(job).status.value == "failed"
    # cambio nome: lo storico segue il job
    app.post("/edit-job?key=studio-rossi/server", data={**JOB, "name": "Server nuovo"})
    assert app.eng.db.last_report("studio-rossi/server-nuovo") and not app.eng.config.job("studio-rossi/server")
    assert app.post("/edit-job", data={**JOB, "name": "Server nuovo"}).status_code == 400
    # sospeso: si trova ancora in elenco
    app.post("/edit-job?key=studio-rossi/server-nuovo", data={**JOB, "name": "Server nuovo", "enabled": ""})
    assert "/edit-job?key=studio-rossi" in app.get("/jobs").text
    app.post("/edit-job?key=studio-rossi/server-nuovo", data={"delete": "1"})
    assert app.eng.config.jobs == []


@pytest.mark.parametrize("change", [{"senders": ""}, {"deadline": "25:00"}, {"when": "days"}, {"client": ""},
                                    {"when": "hours", "every_hours": "0"}])
def test_wrong_jobs_are_refused(app, change):
    accept(app)
    before = app.path.read_bytes()
    assert app.post("/edit-job", data={**JOB, **change}).status_code == 400
    assert app.path.read_bytes() == before


def test_hand_written_settings_survive(app):
    raw = yaml.safe_load(app.path.read_text())
    raw["clients"] = [{"name": "A", "note": "x", "jobs": [
        {"name": "B", "match": {"host": "SRV", "mailboxes": ["m"]}, "schedule": {"days": ["lun"], "deadline": "06:00"}}]}]
    app.path.write_text(yaml.safe_dump(raw))
    accept(app)
    assert 'name="day_mon" value="1" checked' in app.get("/edit-job?key=a/b").text
    app.post("/edit-job?key=a/b", data={**JOB, "client": "A", "name": "B", "senders": ""})
    saved = yaml.safe_load(app.path.read_text())["clients"][0]
    assert saved["note"] == "x" and saved["jobs"][0]["match"] == {"host": "SRV", "mailboxes": ["m"]}
    assert app.path.with_name("config.yaml.bak").exists()


def test_general(app):
    accept(app)
    data = {"language": "en", "timezone": "Europe/Rome", "poll": "10", "remind": "0", "digest": "", "resolved": "1"}
    assert app.post("/general", data=data).status_code == 303
    c = app.eng.config
    assert (c.language, c.poll_interval_minutes, c.notifications.warning_digest_time) == ("en", 10, None)
    assert app.post("/general", data={**data, "poll": "abc"}).status_code == 400
    assert app.get("/general").status_code == 200 and app.get("/license").status_code == 200


ROOT = Path(__file__).resolve().parent.parent
TEXTS = {x: json.loads((ROOT / f"vigila/i18n/{x}.json").read_text(encoding="utf-8")) for x in LANGUAGES}


@pytest.mark.parametrize("lang", LANGUAGES)
def test_every_text_exists_in_every_language(lang):
    it, other = TEXTS["it"], TEXTS[lang]
    assert it.keys() == other.keys() and all(v.strip() for v in other.values())
    for key in it:
        assert sorted(re.findall(r"{\w+}", it[key])) == sorted(re.findall(r"{\w+}", other[key])), key
    keys = set()
    for f in [*(ROOT / "vigila").rglob("*.html"), *(ROOT / "vigila").rglob("*.py")]:
        keys |= set(re.findall(r"""(?:_\(|\bt\([\w. ()]+, |done\(request, )['"]([a-z_]+\.[a-z_0-9]+)['"][,)]""",
                               f.read_text(encoding="utf-8")))
    assert len(keys) > 150 and not keys - other.keys()
    for name in ("manual", "news"):
        text = (ROOT / f"vigila/web/texts/{name}-{lang}.md").read_text(encoding="utf-8")
        assert not set(re.findall(r"\[\[(.+?)\]\]", text)) - other.keys()
    assert f"## {__version__} " in text  # the news of this version


@pytest.mark.parametrize("lang", LANGUAGES)
def test_manuals_have_the_same_parts(lang):
    def shape(x):
        text = (ROOT / f"vigila/web/texts/manual-{x}.md").read_text(encoding="utf-8")
        return [re.match(r"#+ |- |> |", r)[0] + "".join(re.findall(r"\[\[.+?\]\]|\]\(.+?\)", r))
                for r in text.splitlines()]
    assert shape(lang) == shape("it")


def test_single_license_file_holds_every_text():
    legal = ROOT / "legal"
    whole = (legal / "LICENZA-LICENSE.txt").read_text(encoding="utf-8-sig")
    for name in TERMS.values():
        text = (legal / f"{name}.txt").read_text(encoding="utf-8")
        assert text.strip() in whole and "Fly System di Toto Alex" in text and "Padova" in text
        assert re.search(rf": {wolmuti.TERMS_VERSION} - ", text.split("\n\n")[0])
        assert re.findall(r"^\d+(?=\. )", text, re.M) == [str(n) for n in range(1, 15)]


def test_every_page_in_every_language(app):
    accept(app)
    for lang in LANGUAGES:
        app.cookies.set("lang", lang)
        for path in ("/", "/jobs", "/unmatched", "/log", "/guide", "/guide/manual", "/guide/news", "/settings", "/general",
                     "/support", "/license", "/edit-job", "/settings/mailbox/new", "/settings/channel/new?type=teams"):
            page = app.get(path)
            assert page.status_code == 200 and f'<html lang="{lang}"' in page.text, path
            assert "[[" not in page.text and not re.search(r">(?:%s)<" % "|".join(map(re.escape, TEXTS[lang])), page.text), path


def test_first_page_speaks_the_language_of_the_browser(app):
    for header, title in (("pt-BR,pt;q=0.9", "Bem-vindo"), ("de-DE, fr;q=0.5", "Bienvenue"), ("ja", "Welcome")):
        assert title in app.get("/welcome", headers={"accept-language": header}).text


def test_theme_and_language_of_the_page(app):
    accept(app)
    app.post("/settings/theme", data={"theme": "dark", "code": "es"})
    assert 'lang="es" data-theme="dark"' in app.get("/").text
    assert app.post("/settings/theme", data={"theme": "x", "code": "es"}).status_code == 400


# -- dati dell'utente ---------------------------------------------------------
def test_export_has_everything_except_passwords(app):
    accept(app)
    app.post("/settings/mailbox/new", data=MAILBOX)
    app.post("/edit-job", data=JOB)
    app.eng.ingest(make_msg("veeam@rossi.example", "=HYPERLINK(1)", "Error: full", date=now_utc()))
    r = app.post("/settings/export")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    assert set(z.namelist()) == {f"{n}.{x}" for n in ("jobs", "mails", "alerts") for x in ("csv", "json")} | {"settings.yaml"}
    everything = b"".join(z.read(n) for n in z.namelist())
    assert b"backup@a.example" in everything and b"pa55word!" not in everything and b"enc:" not in everything
    assert "'=HYPERLINK(1)" in z.read("mails.csv").decode("utf-8-sig")  # mai una formula nel foglio di calcolo
    assert json.loads(z.read("mails.json"))[0]["subject"] == "=HYPERLINK(1)"


def test_log_shows_what_was_not_sent(app):
    accept(app)
    app.cookies.set("lang", "it")
    app.eng.db.log_event(None, "test", "Uno")
    app.eng.db.log_event(None, "failed", "Due", delivery="Telegram: rete assente")
    app.eng.db.log_event(None, "resolved", "Tre", delivery="-")
    app.eng.db.log_event(None, "missing", "Quattro | Posta: rifiutata")  # scritto da una versione precedente
    everything, unsent = app.get("/log").text, app.get("/log?show=unsent").text
    assert all(x in everything for x in ("Uno", "Due", "Tre", "Quattro")) and "Solo nel programma" in everything
    assert "Due" in unsent and "rete assente" in unsent and "Posta: rifiutata" in unsent and "Tre" not in unsent
    assert "Tre" not in app.get("/log?show=problems").text


def test_support_preview_sends_nothing(app, calls):
    accept(app)
    page = app.post("/support", data={"kind": "idea", "message": "Una bella idea", "email": "io@a.example", "preview": "1"})
    assert "Email di risposta: io@a.example" in page.text and not [c for c in calls if c[1] == "/feedback"]


# -- dati di esempio ----------------------------------------------------------
def test_example_data_never_touch_the_real_ones(app):
    accept(app)
    assert "Studio Legale Aurora" not in app.get("/").text
    app.post("/demo", data={"on": "1"})
    page = app.get("/").text
    assert "Studio Legale Aurora" in page and "Not enough free space" in page
    assert app.get("/jobs").status_code == 200 and app.get("/jobs/studio-legale-aurora/server-gestionale").status_code == 200
    app.post("/jobs/studio-legale-aurora/server-gestionale/ack")
    assert app.eng.db.reports_for("studio-legale-aurora/server-gestionale") == []
    assert app.eng.db.job_state("studio-legale-aurora/server-gestionale") is None
    assert "Aurora" not in app.get("/settings").text
    app.post("/demo", data={})
    assert "Studio Legale Aurora" not in app.get("/").text


def test_example_data_states():
    from vigila.demo import demo_engine
    states = [v.status.value for v in demo_engine("it").views()]
    assert sorted(states) == ["failed", "missing", "ok", "ok", "ok", "ok", "ok", "warning"]
