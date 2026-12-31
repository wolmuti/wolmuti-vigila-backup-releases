"""Read new messages from one or more IMAP mailboxes.

Messages are never deleted or moved: Vigila Backup only reads. It remembers the last
UID seen for every mailbox/folder, so each mail is processed once.
"""
from __future__ import annotations

import base64
import imaplib
import logging
import re
from datetime import datetime, timedelta, timezone
from typing import Iterator

from ..config import Mailbox
from ..models import MailMessage
from ..net import tls_context
from .message import parse_raw

log = logging.getLogger(__name__)

BATCH = 50


class ImapError(RuntimeError):
    def __init__(self, text: str, kind: str | None = None):
        super().__init__(text)
        self.kind = kind


def _connect(mb: Mailbox) -> imaplib.IMAP4:
    try:
        if mb.ssl:
            conn = imaplib.IMAP4_SSL(mb.host, mb.port, ssl_context=tls_context(), timeout=60)
        else:
            conn = imaplib.IMAP4(mb.host, mb.port, timeout=60)
            if "STARTTLS" in conn.capabilities:
                conn.starttls(ssl_context=tls_context())
        conn.login(mb.username, mb.password)
        return conn
    except (imaplib.IMAP4.error, OSError) as exc:
        raise ImapError(str(exc)) from exc


def _utf7(folder: str) -> str:
    """Folder names with accents travel in the modified UTF-7 of RFC 3501."""
    if not folder.isascii():
        folder = folder.replace("&", "&-")

    def encode(m: re.Match) -> str:
        code = base64.b64encode(m[0].encode("utf-16-be")).decode().rstrip("=")
        return f"&{code.replace('/', ',')}-"
    return re.sub(r"[^\x20-\x7e]+", encode, folder)


def _quote(folder: str) -> str:
    return '"' + _utf7(folder).replace("\\", "\\\\").replace('"', '\\"') + '"'


def fetch_new(mb: Mailbox, state: dict[str, tuple[int, int]]) -> Iterator[tuple[str, int, int, MailMessage]]:
    """Yield (folder, uidvalidity, uid, message) for mails newer than `state`.

    `state` maps folder -> (uidvalidity, last_uid). When a folder is seen for
    the first time, or its UIDVALIDITY changed, only mails from the last
    `initial_days` days are read.
    """
    conn = _connect(mb)
    closed = []
    try:
        for folder in mb.folders:
            typ, _ = conn.select(_quote(folder), readonly=True)
            if typ != "OK":
                log.warning("%s: cannot open folder %s", mb.name, folder)
                closed.append(folder)
                continue
            typ, data = conn.response("UIDVALIDITY")
            uidvalidity = int(data[0]) if data and data[0] else 0
            known = state.get(folder)
            if known and known[0] == uidvalidity:
                criteria = f"UID {known[1] + 1}:*"
            else:
                since = (datetime.now(timezone.utc) - timedelta(days=mb.initial_days)).strftime("%d-%b-%Y")
                criteria = f"SINCE {since}"
            typ, data = conn.uid("SEARCH", None, criteria)
            if typ != "OK":
                continue
            uids = [int(u) for u in (data[0] or b"").split()]
            if known and known[0] == uidvalidity:
                uids = [u for u in uids if u > known[1]]  # "N:*" always returns the last one
            for i in range(0, len(uids), BATCH):
                chunk = uids[i:i + BATCH]
                typ, rows = conn.uid("FETCH", ",".join(map(str, chunk)), "(UID INTERNALDATE BODY.PEEK[])")
                if typ != "OK":
                    continue
                for row in rows:
                    if not isinstance(row, tuple):
                        continue
                    header = row[0].decode(errors="replace")
                    m = re.search(r"UID (\d+)", header)
                    if not m:
                        continue
                    uid = int(m.group(1))
                    internal = imaplib.Internaldate2tuple(row[0])
                    fallback = datetime(*internal[:6], tzinfo=timezone.utc) if internal else None
                    try:
                        msg = parse_raw(row[1], mailbox=mb.name, uid=f"{folder}:{uid}", fallback_date=fallback)
                    except Exception:  # noqa: BLE001
                        log.exception("%s: cannot parse UID %s", mb.name, uid)
                        continue
                    yield folder, uidvalidity, uid, msg
        if closed:  # the others have been read: now say that something is missing
            raise ImapError(", ".join(closed), "folder")
    finally:
        try:
            conn.logout()
        except Exception:  # noqa: BLE001
            pass


def test_connection(mb: Mailbox) -> list[str]:
    """Log in, open the folders to read and return the folder list. Raises ImapError on failure."""
    conn = _connect(mb)
    try:
        closed = [f for f in mb.folders if conn.select(_quote(f), readonly=True)[0] != "OK"]
        if closed:
            raise ImapError(", ".join(closed), "folder")
        typ, data = conn.list()
        folders = []
        for line in data or []:
            if isinstance(line, bytes):
                m = re.search(rb'"([^"]*)"\s*$|(\S+)\s*$', line)
                if m:
                    folders.append((m.group(1) or m.group(2)).decode(errors="replace"))
        return folders
    finally:
        try:
            conn.logout()
        except Exception:  # noqa: BLE001
            pass
