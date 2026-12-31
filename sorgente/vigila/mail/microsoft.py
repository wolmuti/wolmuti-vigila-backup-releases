"""Read new messages from Microsoft 365 mailboxes, with Microsoft Graph.

Microsoft no longer accepts a password over IMAP: the person signs in on Microsoft's
own page (OAuth 2.0 authorization code with PKCE) and the program receives an access
that can be revoked at any time. It asks for Mail.Read, the smallest permission that
gives the text of the mails: with it Microsoft itself refuses any change.
IMAP.AccessAsUser.All would also allow deleting them.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterator

from ..config import Mailbox
from ..models import MailMessage
from ..net import tls_context
from ..secrets import SecretError, protect, reveal
from .imap_reader import ImapError
from .message import parse_raw

log = logging.getLogger(__name__)

LOGIN = "https://login.microsoftonline.com"
GRAPH = "https://graph.microsoft.com/v1.0"
RETURN_PATH = "/microsoft/return"
# Registration of Wolmuti Vigila Backup at Microsoft. It is a public identifier, not a key.
# While it is empty every mailbox needs its own, written in the form.
CLIENT_ID = ""
OVERLAP = timedelta(days=1)  # a mail can appear late, or be moved to the folder by hand
PAGE = 100
MAX_SIZE = 40_000_000
SIGN_IN_TIME = 15 * 60


class MicrosoftError(ImapError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """The access must never follow a redirect to another server."""

    def redirect_request(self, *args, **kwargs):
        return None


def _open(req: urllib.request.Request) -> bytes:
    opener = urllib.request.build_opener(_NoRedirect, urllib.request.HTTPSHandler(context=tls_context()))
    with opener.open(req, timeout=60) as resp:
        return resp.read(MAX_SIZE)


def _json(data: bytes) -> dict:
    try:
        value = json.loads(data)
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def scopes(mb: Mailbox) -> str:
    return "openid profile offline_access " + ("Mail.Read.Shared" if mb.shared else "Mail.Read")


def sign_in_error(error: str, description: str = "") -> MicrosoftError:
    """Microsoft's answer in one of our kinds of error. Its number is kept, to look it up."""
    m = re.search(r"AADSTS(\d+)", description)
    number = m[1] if m else ""
    if error == "consent_required" or number in ("65001", "65004", "90094", "90095", "90008"):
        kind = "consent"
    elif error in ("invalid_client", "unauthorized_client") or number in ("700016", "7000218", "50011", "90002", "50194"):
        kind = "app"
    elif error in ("invalid_grant", "interaction_required", "login_required", "access_denied"):
        kind = "signin"
    else:
        kind = "other"
    return MicrosoftError(f"AADSTS{number}" if number else re.sub(r"[^\w.-]", "", error)[:60], kind)


def _token(mb: Mailbox, **values) -> dict:
    data = urllib.parse.urlencode({"client_id": mb.client_id, "scope": scopes(mb), **values}).encode()
    url = f"{LOGIN}/{urllib.parse.quote(mb.tenant, safe='')}/oauth2/v2.0/token"
    try:
        answer = _json(_open(urllib.request.Request(url, data=data)))
    except urllib.error.HTTPError as exc:
        body = _json(exc.read(100_000))
        raise sign_in_error(str(body.get("error", exc.code)), str(body.get("error_description", ""))) from None
    except OSError as exc:
        raise MicrosoftError(str(exc)) from exc
    if not answer.get("access_token"):
        raise MicrosoftError("no access_token")
    return answer


def _account(id_token: str) -> str:
    """Address of who signed in, only to show it. The token comes straight from Microsoft over TLS."""
    try:
        part = id_token.split(".")[1]
        return str(json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("preferred_username") or "")
    except (IndexError, ValueError, AttributeError):
        return ""


class Accounts:
    """The accesses given by Microsoft: saved encrypted in the archive, renewed at every use."""

    def __init__(self, db, folder: Callable[[], Path]):
        self.db, self.folder = db, folder
        self._lock = threading.RLock()
        self._ready: dict[str, tuple[str, float]] = {}  # access tokens last about an hour: memory only
        self._waiting: dict[str, dict] = {}

    # -- signing in --------------------------------------------------------------
    def start(self, mb: Mailbox, redirect: str) -> str:
        """Address of Microsoft's page where the person signs in."""
        state, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
        with self._lock:
            now = time.time()
            self._waiting = {k: v for k, v in self._waiting.items() if v["until"] > now}
            self._waiting[state] = {"key": mb.key, "verifier": verifier, "redirect": redirect,
                                    "until": now + SIGN_IN_TIME}
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
        return f"{LOGIN}/{urllib.parse.quote(mb.tenant, safe='')}/oauth2/v2.0/authorize?" + urllib.parse.urlencode({
            "client_id": mb.client_id, "response_type": "code", "redirect_uri": redirect, "response_mode": "query",
            "scope": scopes(mb), "state": state, "code_challenge": challenge, "code_challenge_method": "S256",
            "prompt": "select_account"})

    def finish(self, mailboxes: list[Mailbox], answer: dict) -> tuple[Mailbox, str]:
        """Exchange the code brought back by the browser. Returns the mailbox and who signed in."""
        with self._lock:
            wait = self._waiting.pop(str(answer.get("state", "")), None)
        mb = next((m for m in mailboxes if wait and m.key == wait["key"]), None)
        if not mb or wait["until"] < time.time():
            raise MicrosoftError("", "signin")
        if not answer.get("code"):
            raise sign_in_error(str(answer.get("error", "")), str(answer.get("error_description", "")))
        got = _token(mb, grant_type="authorization_code", code=str(answer["code"]), redirect_uri=wait["redirect"],
                     code_verifier=wait["verifier"])
        if not got.get("refresh_token"):
            raise MicrosoftError("no refresh_token")
        self._save(mb, got)
        return mb, _account(str(got.get("id_token", "")))

    # -- using the access --------------------------------------------------------
    @staticmethod
    def _name(key: str) -> str:
        return f"microsoft:{key}"

    def _save(self, mb: Mailbox, got: dict) -> None:
        with self._lock:
            if got.get("refresh_token"):
                self.db.set_meta(self._name(mb.key), protect(str(got["refresh_token"]), self.folder()))
            self._ready[mb.key] = (str(got["access_token"]), time.time() + int(got.get("expires_in", 3600)) - 300)

    def signed_in(self, mb: Mailbox) -> bool:
        return bool(self.db.get_meta(self._name(mb.key)))

    def forget(self, key: str) -> None:
        with self._lock:
            self._ready.pop(key, None)
            self.db.set_meta(self._name(key), None)

    def access(self, mb: Mailbox, renew: bool = False) -> str:
        with self._lock:
            token, until = self._ready.get(mb.key, ("", 0.0))
            if token and until > time.time() and not renew:
                return token
            saved = self.db.get_meta(self._name(mb.key))
            if not saved:
                raise MicrosoftError("", "signin")
            try:
                refresh = reveal(saved, self.folder())
            except SecretError as exc:
                raise MicrosoftError(str(exc), "signin") from exc
            got = _token(mb, grant_type="refresh_token", refresh_token=refresh)
            self._save(mb, got)
            return str(got["access_token"])


# -- reading ---------------------------------------------------------------------
class _Reader:
    def __init__(self, mb: Mailbox, accounts: Accounts):
        self.mb, self.accounts = mb, accounts
        self.base = f"{GRAPH}/users/{urllib.parse.quote(mb.shared, safe='@')}" if mb.shared else f"{GRAPH}/me"

    def get(self, url: str, again: bool = True) -> bytes:
        if not url.startswith(GRAPH + "/"):  # the next page is chosen by the server
            raise MicrosoftError("unexpected address")
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.accounts.access(self.mb)}"})
        try:
            return _open(req)
        except urllib.error.HTTPError as exc:
            if exc.code == 401 and again:
                self.accounts.access(self.mb, renew=True)
                return self.get(url, again=False)
            code = str((_json(exc.read(100_000)).get("error") or {}).get("code") or exc.code)
            kind = {401: "signin", 403: "access", 404: "access"}.get(exc.code, "other")
            raise MicrosoftError(f"{exc.code} {code}"[:100], kind) from exc
        except OSError as exc:
            raise MicrosoftError(str(exc)) from exc

    def pages(self, path: str, **query) -> Iterator[dict]:
        url = f"{self.base}/{path}?" + urllib.parse.urlencode({f"${k}": v for k, v in query.items()},
                                                              quote_via=urllib.parse.quote)
        while url:
            page = _json(self.get(url))
            yield from page.get("value") or []
            url = page.get("@odata.nextLink")

    def child(self, parent: str, name: str) -> str | None:
        path = f"mailFolders/{urllib.parse.quote(parent, safe='')}/childFolders" if parent else "mailFolders"
        for f in self.pages(path, select="id,displayName", top=PAGE):
            if str(f.get("displayName", "")).casefold() == name.casefold():
                return f["id"]
        return None

    def folder(self, name: str) -> str | None:
        """INBOX always works; the others are written as in the mail program, with / between levels."""
        parts = [p.strip() for p in name.split("/") if p.strip()]
        if not parts:
            return None
        if parts[0].casefold() == "inbox":
            found = "inbox"
        else:  # rules often put the backup mails in a folder inside the inbox
            found = self.child("", parts[0]) or self.child("inbox", parts[0])
        for part in parts[1:]:
            found = found and self.child(found, part)
        return found


def _validity(mb: Mailbox) -> int:
    """Takes the place of the UIDVALIDITY (the "uid" is the time a mail arrived): new for every new access."""
    return zlib.crc32(mb.key.encode())


def _time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def fetch_new(mb: Mailbox, state: dict[str, tuple[int, int]], accounts: Accounts,
              seen: Callable[[str], bool] = lambda message_id: False
              ) -> Iterator[tuple[str, int, int, MailMessage]]:
    """Like imap_reader.fetch_new. `seen` tells which Message-ID are already in the archive."""
    reader, validity, closed = _Reader(mb, accounts), _validity(mb), []
    for name in mb.folders:
        folder = reader.folder(name)
        if not folder:
            log.warning("%s: cannot open folder %s", mb.name, name)
            closed.append(name)
            continue
        known = state.get(name)
        if known and known[0] == validity:
            since = datetime.fromtimestamp(known[1], timezone.utc) - OVERLAP
        else:
            since = datetime.now(timezone.utc) - timedelta(days=mb.initial_days)
        # the list is read before the mails: they change nothing, but downloading them takes time
        found = list(reader.pages(f"mailFolders/{urllib.parse.quote(folder, safe='')}/messages",
                                  select="id,internetMessageId,receivedDateTime", orderby="receivedDateTime asc",
                                  filter=f"receivedDateTime ge {since:%Y-%m-%dT%H:%M:%SZ}", top=PAGE))
        for item in found:
            if seen(str(item.get("internetMessageId") or "").strip()):
                continue
            received = _time(item["receivedDateTime"])
            try:
                raw = reader.get(f"{reader.base}/messages/{urllib.parse.quote(item['id'], safe='')}/$value")
            except MicrosoftError as exc:
                if isinstance(exc.__cause__, urllib.error.HTTPError) and exc.__cause__.code == 404:
                    continue  # deleted or moved in the meantime
                raise
            try:
                msg = parse_raw(raw, mailbox=mb.name, uid=f"{name}:{item['id']}", fallback_date=received)
            except Exception:  # noqa: BLE001
                log.exception("%s: cannot parse a mail of %s", mb.name, received)
                continue
            yield name, validity, int(received.timestamp()), msg
    if closed:
        raise MicrosoftError(", ".join(closed), "folder")


def test_connection(mb: Mailbox, accounts: Accounts) -> list[str]:
    """Open the folders to read, and one page of the first. Raises MicrosoftError on failure."""
    reader = _Reader(mb, accounts)
    names = [str(f.get("displayName", "")) for f in reader.pages("mailFolders", select="id,displayName", top=PAGE)]
    closed = [f for f in mb.folders if not reader.folder(f)]
    if closed:
        raise MicrosoftError(", ".join(closed), "folder")
    return names
