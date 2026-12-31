"""Services of wolmuti.com: anonymous statistics, new versions, support requests.

Nothing is sent before the terms are accepted. Mail content, addresses, customers
and passwords are never part of the statistics.
"""
from __future__ import annotations

import json
import locale
import logging
import os
import platform
import re
import secrets
import subprocess
import sys
import threading
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

from . import __version__
from .db import Database, from_iso, iso, now_utc
from .net import tls_context

log = logging.getLogger(__name__)

APP = "vigila-backup"
API = os.environ.get("VIGILA_WOLMUTI_API", "https://wolmuti.com/wp-json/wolmuti/v1")
EMAIL = "support@wolmuti.com"
TERMS_VERSION = 1
# time to turn the message off in Settings after accepting the terms
FIRST_MESSAGE_DELAY = timedelta(minutes=10)
_lock = threading.Lock()

DEFAULTS = {"terms": 0, "accepted_at": None, "install_stats": True, "usage_stats": False, "usage_id": "",
            "last_version": "", "last_ping": "", "to_delete": [], "last_update_check": "", "update": None}


def state(db: Database) -> dict:
    return {**DEFAULTS, **(db.get_meta("wolmuti") or {})}


def _change(db: Database, **values) -> dict:
    with _lock:
        s = {**state(db), **values}
        db.set_meta("wolmuti", s)
        return s


def accepted(db: Database) -> bool:
    return state(db)["terms"] >= TERMS_VERSION


def accept(db: Database, usage_stats: bool) -> None:
    _change(db, terms=TERMS_VERSION, accepted_at=iso(now_utc()))
    set_statistics(db, state(db)["install_stats"], usage_stats)


def set_statistics(db: Database, install: bool, usage: bool) -> None:
    s = state(db)
    usage_id, to_delete = s["usage_id"], list(s["to_delete"])
    if usage and not usage_id:
        usage_id = secrets.token_hex(16)
    if not usage and usage_id:
        to_delete.append(usage_id)
        usage_id = ""
    _change(db, install_stats=install, usage_stats=usage, usage_id=usage_id, to_delete=to_delete)


# -- computer -------------------------------------------------------------------
def os_name() -> str:
    return {"win32": "windows", "darwin": "macos"}.get(sys.platform, "linux")


def arch() -> str:
    m = platform.machine().lower()
    return {"amd64": "x86_64", "arm64": "aarch64"}.get(m, m)


def country() -> str:
    """Country from the computer's regional settings, never from the IP address."""
    value = ""
    try:
        if sys.platform == "win32":
            import ctypes
            buf = ctypes.create_unicode_buffer(85)
            ctypes.windll.kernel32.GetSystemDefaultLocaleName(buf, 85)
            value = buf.value
        elif sys.platform == "darwin":
            value = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLocale"], capture_output=True,
                                   text=True, timeout=5).stdout
        else:
            value = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
            for path in ("/etc/locale.conf", "/etc/default/locale"):
                if value in ("", "C", "POSIX", "C.UTF-8") and Path(path).is_file():
                    m = re.search(r'^LANG="?([^"\n]+)', Path(path).read_text(), re.M)
                    value = m.group(1) if m else ""
            value = value or (locale.getlocale()[0] or "")
    except Exception:  # noqa: BLE001 - only a statistic
        log.debug("country not available", exc_info=True)
    m = re.match(r"[A-Za-z]{2,3}[-_]([A-Za-z]{2})\b", value.strip())
    return m.group(1).upper() if m else ""


# -- calls ----------------------------------------------------------------------
def _call(method: str, path: str, payload: dict | None = None, timeout: int = 20):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Content-Type": "application/json",
                                          "User-Agent": f"VigilaBackup/{__version__}"})
    with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as resp:  # noqa: S310
        text = resp.read(1_000_000).decode("utf-8", "replace")
    try:
        return json.loads(text)
    except ValueError:
        return {}


def version_key(v: str) -> tuple:
    """0.2.0-beta.10 > 0.2.0-beta.2, and 0.2.0 > every 0.2.0-beta."""
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)(?:-beta\.(\d+))?", str(v).strip())
    if not m:
        return ()
    return (*map(int, m.group(1, 2, 3)), int(m.group(4)) if m.group(4) else 1_000_000)


def check_update(db: Database) -> dict | None:
    """Ask wolmuti.com for the latest version. Returns {version, page} if newer than this one."""
    r = _call("GET", "/versione?" + urllib.parse.urlencode({"app": APP}))
    version, page = str(r.get("versione", "")), str(r.get("pagina", ""))
    newer = None
    if version_key(version) and version_key(version) > version_key(__version__):
        ok = urllib.parse.urlsplit(page)
        trusted = ok.scheme == "https" and ok.hostname in ("wolmuti.com", "www.wolmuti.com")
        newer = {"version": version, "page": page if trusted else "https://wolmuti.com"}
    _change(db, update=newer)
    return newer


def available_update(db: Database) -> dict | None:
    u = state(db)["update"]
    return u if u and version_key(u["version"]) > version_key(__version__) else None


def tick(db: Database, lang: str, now: datetime | None = None) -> None:
    """Called from time to time by the service. Without network nothing breaks: it tries again later."""
    s = state(db)
    if s["terms"] < TERMS_VERSION:
        return
    now = now or now_utc()
    today = now.date().isoformat()

    def attempt(action) -> bool:
        try:
            action()
            return True
        except Exception as exc:  # noqa: BLE001
            log.info("wolmuti.com: %s", exc)
            return False

    if s["last_version"] != __version__ and now - from_iso(s["accepted_at"]) >= FIRST_MESSAGE_DELAY:
        done = not s["install_stats"] or attempt(lambda: _call("POST", "/installazione", {
            "app": APP, "evento": "aggiornamento" if s["last_version"] else "installazione", "versione": __version__,
            "versione_precedente": s["last_version"], "os": os_name(), "arch": arch(), "lingua": lang,
            "paese": country()}))
        if done:
            _change(db, last_version=__version__)
    if s["usage_stats"] and s["usage_id"] and s["last_ping"] != today:
        if attempt(lambda: _call("POST", "/ping", {
                "app": APP, "id": s["usage_id"], "versione": __version__, "os": os_name(), "arch": arch(),
                "paese": country()})):
            _change(db, last_ping=today)
    for old in s["to_delete"]:
        if attempt(lambda: _call("DELETE", "/ping?" + urllib.parse.urlencode({"id": old}))):
            _change(db, to_delete=[x for x in state(db)["to_delete"] if x != old])
    if s["last_update_check"] != today:
        _change(db, last_update_check=today)
        attempt(lambda: check_update(db))


# -- support --------------------------------------------------------------------
KINDS = ("problema", "feedback", "idea")


def log_tail(folder: Path | None, hidden: list[str], size: int = 60 * 1024) -> str:
    """Last part of the log, without the passwords in use."""
    path = (folder or Path(".")) / "logs" / "vigila.log"
    if not path.is_file():
        return ""
    data = path.read_bytes()
    text = data[-size:].decode("utf-8", "replace")
    if len(data) > size:
        text = text.split("\n", 1)[-1]
    for value in hidden:
        if len(value) >= 4:
            text = text.replace(value, "***")
    return text


def compose(kind: str, message: str, name: str, email: str, lang: str, log_text: str) -> dict:
    kind = kind if kind in KINDS else "problema"
    text = (f"Tipo: {kind}\nNome: {name}\nEmail di risposta: {email}\nVersione: {__version__} (beta)\n"
            f"Sistema: {os_name()} {arch()}\nLingua: {lang}\n\n{message.strip()}")
    if log_text:
        text += f"\n\n----- LOG -----\n{log_text}"
    return {"app": APP, "versione": __version__, "os": os_name(), "arch": arch(), "lingua": lang, "tipo": kind,
            "nome": name, "email": email, "messaggio": message.strip(),
            "oggetto": f"[Vigila Backup {__version__} BETA] {kind}", "testo": text}


def send_report(report: dict) -> int:
    r = _call("POST", "/feedback", report)
    return int(r.get("id") or 0) if isinstance(r, dict) else 0
