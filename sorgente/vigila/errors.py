"""Connection errors in plain words: what happened and what to do."""
from __future__ import annotations

import imaplib
import smtplib
import socket
import ssl
import urllib.error

from .i18n import t

KINDS = ("auth", "address", "certificate", "timeout", "refused", "folder", "signin", "consent", "app", "access",
         "other")


def kind_of(exc: BaseException | None) -> str:
    while exc is not None:
        if getattr(exc, "kind", None) in KINDS:
            return exc.kind
        if isinstance(exc, urllib.error.HTTPError):
            return "auth" if exc.code in (401, 403, 404) else "other"
        if isinstance(exc, urllib.error.URLError) and isinstance(exc.reason, BaseException):
            exc = exc.reason
            continue
        if isinstance(exc, smtplib.SMTPAuthenticationError):
            return "auth"
        if isinstance(exc, ssl.SSLCertVerificationError):
            return "certificate"
        if isinstance(exc, socket.gaierror):
            return "address"
        if isinstance(exc, TimeoutError):
            return "timeout"
        if isinstance(exc, ConnectionError):
            return "refused"
        if isinstance(exc, imaplib.IMAP4.error) and not isinstance(exc, imaplib.IMAP4.abort):
            return "auth"
        exc = exc.__cause__
    return "other"


def pack(exc: BaseException) -> dict:
    """Saved in the archive, so that every reader sees it in their own language."""
    return {"kind": kind_of(exc), "detail": str(exc)[:300]}


def explain(lang: str, error: BaseException | dict | str) -> str:
    e = pack(error) if isinstance(error, BaseException) else error
    if not isinstance(e, dict):  # written by a version before 0.3.0
        e = {"kind": "other", "detail": str(e)}
    text = t(lang, f"error.{e['kind'] if e.get('kind') in KINDS else 'other'}")
    return f"{text} ({e['detail']})" if e.get("detail") else text
