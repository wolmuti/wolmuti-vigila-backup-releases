"""Caselle Microsoft 365 contro un server di prova che risponde come Microsoft: accesso, lettura, errori."""
import base64
import hashlib
import json
import threading
import urllib.parse
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

from vigila import errors, wolmuti
from vigila.config import ConfigError, load_config, parse_config
from vigila.db import Database
from vigila.engine import Engine
from vigila.mail import microsoft
from vigila.mail.imap_reader import ImapError
from vigila.store import ConfigStore, create_starter
from vigila.web.app import create_app

from helpers import make_raw

APP = "11111111-2222-3333-4444-555555555555"
FORM = {"type": "microsoft365", "name": "Cliente", "client_id": APP, "folders": "INBOX\nINBOX/Backup"}
NOW = datetime.now(timezone.utc).replace(microsecond=0)


def z(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


class Cloud:
    """Lo stato del server di prova."""

    def __init__(self):
        self.calls, self.tokens, self.codes = [], {"n": 0}, {}
        self.token_error = self.graph_error = None
        self.next_page = None
        self.mails = {"inbox": [], "f-backup": []}

    def add(self, folder, n, when, subject):
        self.mails[folder].append({"id": f"m{n}/=", "internetMessageId": f"<{n}@t>", "receivedDateTime": z(when),
                                   "raw": make_raw("veeam@a.example", subject, "Veeam", when, msgid=f"<{n}@t>")})


@pytest.fixture
def cloud(monkeypatch):
    c = Cloud()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def answer(self, code, body, headers=()):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            for k, v in headers:
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            form = dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode()))
            c.calls.append(("POST", self.path, form))
            if c.token_error:
                return self.answer(400, {"error": c.token_error[0], "error_description": c.token_error[1]})
            if form["grant_type"] == "authorization_code":
                challenge = base64.urlsafe_b64encode(hashlib.sha256(form["code_verifier"].encode()).digest())
                if c.codes.get(form["code"]) != challenge.rstrip(b"=").decode():
                    return self.answer(400, {"error": "invalid_grant", "error_description": "AADSTS501481: PKCE"})
            elif form["refresh_token"] != f"refresh-{c.tokens['n']}":
                return self.answer(400, {"error": "invalid_grant", "error_description": "AADSTS70000: old"})
            c.tokens["n"] += 1
            who = base64.urlsafe_b64encode(json.dumps({"preferred_username": "backup@a.example"}).encode()).decode()
            self.answer(200, {"access_token": f"access-{c.tokens['n']}", "expires_in": 3600,
                              "refresh_token": f"refresh-{c.tokens['n']}", "id_token": f"x.{who.rstrip('=')}.y"})

        def do_GET(self):
            url = urllib.parse.urlsplit(self.path)
            path, q = url.path, dict(urllib.parse.parse_qsl(url.query))
            c.calls.append(("GET", urllib.parse.unquote(path), q))
            if self.headers["Authorization"] != f"Bearer access-{c.tokens['n']}":
                return self.answer(401, {"error": {"code": "InvalidAuthenticationToken"}})
            if c.graph_error:
                return self.answer(*c.graph_error)
            path = path.split("/me/")[-1] if "/me/" in path else path.split("/users/", 1)[1].split("/", 1)[1]
            if path == "mailFolders":
                return self.answer(200, {"value": [{"id": "f-in", "displayName": "Posta in arrivo"}]})
            if path == "mailFolders/inbox/childFolders":
                return self.answer(200, {"value": [{"id": "f-backup", "displayName": "Backup"}]})
            if path.endswith("/$value"):
                mail_id = urllib.parse.unquote(path.split("/")[1])
                return self.answer(200, next(m["raw"] for ms in c.mails.values() for m in ms if m["id"] == mail_id))
            folder = path.split("/")[1]
            assert q["$orderby"] == "receivedDateTime asc"
            since = q["$filter"].removeprefix("receivedDateTime ge ")
            found = sorted((m for m in c.mails[folder] if m["receivedDateTime"] >= since),
                           key=lambda m: m["receivedDateTime"])
            skip = int(q.get("$skip", 0))  # una mail per pagina
            page = {"value": [{k: v for k, v in m.items() if k != "raw"} for m in found[skip:skip + 1]]}
            if len(found) > skip + 1:
                query = urllib.parse.urlencode({**q, "$skip": skip + 1})
                page["@odata.nextLink"] = c.next_page or f"{microsoft.GRAPH}/me/{path}?{query}"
            self.answer(200, page)

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv:
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        monkeypatch.setattr(microsoft, "LOGIN", base)
        monkeypatch.setattr(microsoft, "GRAPH", base + "/v1.0")
        monkeypatch.setattr(wolmuti, "_call", lambda *a, **k: {})
        yield c
        srv.shutdown()


@pytest.fixture
def app(tmp_path, cloud):
    path = tmp_path / "config.yaml"
    create_starter(path)
    cfg = load_config(path)
    eng = Engine(cfg, Database(cfg.database), notifier=lambda c, a: [])
    client = TestClient(create_app(eng, ConfigStore(path)), base_url="http://localhost:8420", follow_redirects=False)
    client.eng, client.path, client.cloud = eng, path, cloud
    client.post("/welcome", data={"accept": "1", "clauses": "1"})
    client.cookies.set("lang", "it")
    return client


def signin_address(c, where):
    page = c.get(where).text
    address = page.split('btn primary" href="')[1].split('"')[0].replace("&amp;", "&")
    return dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(address).query))


def connect(c, **form):
    where = c.post("/settings/mailbox/new", data={**FORM, **form}).headers["location"]
    q = signin_address(c, where)
    c.cloud.codes["code-1"] = q["code_challenge"]
    return q, c.get("/microsoft/return", params={"code": "code-1", "state": q["state"]})


def test_sign_in_asks_only_to_read(app):
    app.eng.db.set_meta("mailbox_errors", {"Cliente": {"kind": "signin", "detail": ""}})
    q, done = connect(app)
    assert q["scope"] == "openid profile offline_access Mail.Read" and q["code_challenge_method"] == "S256"
    assert q["redirect_uri"] == "http://localhost:8420/microsoft/return"
    assert "ok=1" in done.headers["location"], done.headers["location"]
    assert app.eng.config.mailboxes[0].username == "backup@a.example"
    assert 'role="alert"' not in app.get("/settings").text
    # l'accesso è salvato cifrato e non si vede da nessuna parte
    saved = app.eng.db.get_meta(f"microsoft:{app.eng.config.mailboxes[0].key}")
    assert saved.startswith("enc:") and "refresh-" not in saved and "refresh-" not in app.path.read_text()
    assert b"refresh-" not in app.post("/settings/export").content
    # lo stesso indirizzo di ritorno non vale due volte
    again = app.get("/microsoft/return", params={"code": "code-1", "state": q["state"]})
    assert "ok=0" in again.headers["location"]


def test_shared_mailbox(app):
    q, _ = connect(app, shared="backup@b.example")
    assert q["scope"].endswith(" Mail.Read.Shared")
    app.cloud.add("inbox", 1, NOW, "[Success] Uno (1 VMs)")
    assert not app.eng.poll_mailboxes()
    assert any("/users/backup@b.example/messages/" in p for _, p, _ in app.cloud.calls)


def test_reads_only_new_mails_and_changes_nothing(app):
    connect(app)
    cloud, eng = app.cloud, app.eng
    cloud.add("inbox", 1, NOW - timedelta(days=30), "[Success] Vecchia (1 VMs)")
    cloud.add("inbox", 2, NOW - timedelta(hours=3), "[Success] Uno (1 VMs)")
    cloud.add("inbox", 3, NOW - timedelta(hours=2), "[Failed] Due (1 VMs)")
    cloud.add("f-backup", 4, NOW - timedelta(hours=1), "[Success] Tre (1 VMs)")
    assert eng.poll_mailboxes() == {}
    assert {r["message_id"] for r in eng.db.all_reports()} == {"<2@t>", "<3@t>", "<4@t>"}

    def downloads():
        return [p for m, p, _ in cloud.calls if p.endswith("/$value")]
    assert len(downloads()) == 3
    # una mail arrivata nello stesso secondo dell'ultima e una comparsa in ritardo non si perdono
    cloud.add("inbox", 5, NOW - timedelta(hours=2), "[Success] Quattro (1 VMs)")
    cloud.add("inbox", 6, NOW - timedelta(hours=5), "[Success] Cinque (1 VMs)")
    eng.poll_mailboxes()
    eng.poll_mailboxes()
    assert len(eng.db.all_reports()) == 5 and len(downloads()) == 5
    assert {m for m, p, _ in cloud.calls if "/v1.0/" in p} == {"GET"}


def test_access_is_renewed_and_the_new_one_is_kept(app):
    connect(app)
    app.eng.accounts._ready.clear()  # come dopo un riavvio
    assert app.eng.poll_mailboxes() == {}
    app.eng.accounts._ready.clear()
    assert app.eng.poll_mailboxes() == {} and app.cloud.tokens["n"] == 3
    app.cloud.tokens["n"] = 9  # l'accesso in memoria non vale più e quello salvato nemmeno
    failed = app.eng.poll_mailboxes()["Cliente"]
    assert failed == {"kind": "signin", "detail": "AADSTS70000"}


@pytest.mark.parametrize("error, number, kind", [
    ("invalid_grant", "AADSTS50173", "signin"), ("invalid_grant", "AADSTS65001", "consent"),
    ("unauthorized_client", "AADSTS700016", "app"), ("invalid_client", "AADSTS7000218", "app"),
    ("temporarily_unavailable", "AADSTS90033", "other")])
def test_refusals_are_explained(app, error, number, kind):
    connect(app)
    app.eng.accounts._ready.clear()
    app.cloud.token_error = (error, f"{number}: text with backup@a.example")
    assert app.eng.poll_mailboxes()["Cliente"] == {"kind": kind, "detail": number}


@pytest.mark.parametrize("answer, kind", [((403, {"error": {"code": "ErrorAccessDenied"}}), "access"),
                                          ((503, b"down"), "other")])
def test_graph_errors(app, answer, kind):
    connect(app)
    app.cloud.graph_error = answer
    assert app.eng.poll_mailboxes()["Cliente"]["kind"] == kind


def test_access_never_goes_to_another_server(app):
    connect(app)
    app.cloud.graph_error = (302, b"", [("Location", "http://127.0.0.1:9/x")])
    assert "302" in app.eng.poll_mailboxes()["Cliente"]["detail"]
    app.cloud.graph_error = None
    app.cloud.next_page = "https://evil.example/v1.0/me"
    app.cloud.add("inbox", 1, NOW, "a")
    app.cloud.add("inbox", 2, NOW, "b")
    assert app.eng.poll_mailboxes()["Cliente"]["detail"] == "unexpected address"


def test_missing_folder(app):
    connect(app, folders="INBOX\nNon c'è")
    app.cloud.add("inbox", 1, NOW, "[Success] Uno (1 VMs)")
    assert app.eng.poll_mailboxes()["Cliente"] == {"kind": "folder", "detail": "Non c'è"}
    assert len(app.eng.db.all_reports()) == 1  # le altre cartelle si leggono lo stesso


def test_consent_refused_and_answers_of_others(app):
    where = app.post("/settings/mailbox/new", data=FORM).headers["location"]
    q = signin_address(app, where)
    refused = app.get("/microsoft/return", params={"error": "access_denied", "state": q["state"],
                                                   "error_description": "AADSTS65004: declined"})
    assert "amministratore" in app.get(refused.headers["location"]).text
    assert "ok=0" in app.get("/microsoft/return?code=x&state=inventato").headers["location"]
    assert not [c for c in app.cloud.calls if c[0] == "POST"]
    assert app.eng.poll_mailboxes()["Cliente"]["kind"] == "signin"


def test_from_another_computer_the_address_is_pasted(app):
    raw = {"web": {"host": "0.0.0.0", "port": 8420, "username": "a", "password": "b"}}
    ConfigStore(app.path).update(lambda r: r.update(raw))
    app.eng.reload(load_config(app.path))
    far = {"host": "server:8420", "authorization": "Basic " + base64.b64encode(b"a:b").decode()}
    app.headers.update(far)
    where = app.post("/settings/mailbox/new", data=FORM).headers["location"]
    q = signin_address(app, where)
    assert q["redirect_uri"] == "http://localhost:8420/microsoft/return"
    assert app.post(where, data={"address": "http://localhost:8420/"}).status_code == 400
    app.cloud.codes["c"] = q["code_challenge"]
    done = app.post(where, data={"address": f"{q['redirect_uri']}?code=c&state={q['state']}"})
    assert "ok=1" in done.headers["location"]


def test_changing_and_deleting(app):
    connect(app)
    key = app.eng.config.mailboxes[0].key
    same = {**FORM, "original": "Cliente", "name": "Nome nuovo"}
    assert "ok=1" in app.post("/settings/mailbox/0", data=same).headers["location"]
    assert app.eng.config.mailboxes[0].key == key  # cambiare nome non toglie l'accesso
    other = {**same, "original": "Nome nuovo", "shared": "altra@a.example"}
    assert app.post("/settings/mailbox/0", data=other).headers["location"].startswith("/microsoft?mailbox=")
    assert app.eng.db.get_meta(f"microsoft:{key}") is None
    assert app.get("/settings/mailbox/0").status_code == 200
    app.post("/settings/mailbox/0", data={"original": "Nome nuovo", "delete": "1"})
    assert app.eng.config.mailboxes == []
    for wrong in ({"client_id": "abc"}, {"client_id": ""}, {"tenant": "a/b"}, {"name": ""}):
        assert app.post("/settings/mailbox/new", data={**FORM, **wrong}).status_code == 400, wrong


def test_written_by_hand():
    box = {"type": "microsoft365", "name": "Il cliente", "client_id": APP}
    mb = parse_config({"mailboxes": [box]}).mailboxes[0]
    assert (mb.kind, mb.key, mb.tenant, mb.folders) == ("microsoft365", "il-cliente", "organizations", ["INBOX"])
    for change in ({"client_id": "x"}, {"tenant": "../x"}, {"type": "pop"}):
        with pytest.raises(ConfigError):
            parse_config({"mailboxes": [{**box, **change}]})


def test_pages_in_every_language(app):
    connect(app)
    for lang in ("it", "en", "fr", "pt", "es"):
        app.cookies.set("lang", lang)
        for path in ("/settings", "/settings/mailbox/new?type=microsoft365", "/settings/mailbox/0",
                     f"/microsoft?mailbox={app.eng.config.mailboxes[0].key}"):
            page = app.get(path)
            assert page.status_code == 200 and ">microsoft." not in page.text, path
    assert app.get("/microsoft?mailbox=x").status_code == 404
    texts = {errors.explain(x, ImapError("", k)) for x in ("it", "en", "fr", "pt", "es")
             for k in ("signin", "consent", "app", "access")}
    assert len(texts) == 20
