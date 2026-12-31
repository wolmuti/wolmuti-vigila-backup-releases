"""Turn raw RFC822 bytes into a MailMessage with a plain text body."""
from __future__ import annotations

import email
import email.policy
import html
import re
from datetime import datetime, timezone
from email.utils import getaddresses, parseaddr, parsedate_to_datetime
from html.parser import HTMLParser

from ..models import MailMessage


class _TextExtractor(HTMLParser):
    BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table", "section"}
    CELL = {"td", "th"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "head"):
            self._skip += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")
        elif tag in self.CELL:
            self.parts.append("\t")

    def handle_endtag(self, tag):
        if tag in ("style", "script", "head"):
            self._skip = max(0, self._skip - 1)
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def html_to_text(markup: str) -> str:
    parser = _TextExtractor()
    try:
        parser.feed(markup)
        parser.close()
        text = "".join(parser.parts)
    except Exception:  # noqa: BLE001 - malformed html: fall back to crude strip
        text = html.unescape(re.sub(r"<[^>]+>", " ", markup))
    lines = [re.sub(r"[ \t\xa0]+", " ", ln).strip() for ln in text.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _body(msg: email.message.EmailMessage) -> str:
    plain, rich = None, None
    for part in msg.walk() if msg.is_multipart() else [msg]:
        if part.get_content_maintype() == "multipart":
            continue
        if part.get_content_disposition() == "attachment":
            # some tools attach the log as .txt / .log: keep it, it is useful
            fname = (part.get_filename() or "").lower()
            if not fname.endswith((".txt", ".log")):
                continue
        ctype = part.get_content_type()
        try:
            content = part.get_content()
        except Exception:  # noqa: BLE001
            payload = part.get_payload(decode=True) or b""
            content = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        if not isinstance(content, str):
            continue
        if ctype == "text/plain":
            plain = (plain + "\n" + content) if plain else content
        elif ctype == "text/html" and rich is None:
            rich = content
    if rich and (not plain or len(plain.strip()) < 40):
        return html_to_text(rich)
    return (plain or "").strip()


def parse_raw(raw: bytes, mailbox: str = "", uid: str = "", fallback_date: datetime | None = None) -> MailMessage:
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    sender = parseaddr(str(msg.get("From", "")))[1].lower()
    to = [a for _, a in getaddresses([str(msg.get("To", "")), str(msg.get("Cc", ""))]) if a]
    try:
        date = parsedate_to_datetime(str(msg.get("Date")))
        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)
    except Exception:  # noqa: BLE001
        date = fallback_date or datetime.now(timezone.utc)
    subject = re.sub(r"\s+", " ", str(msg.get("Subject", ""))).strip()
    message_id = str(msg.get("Message-ID", "")).strip() or f"<{mailbox}:{uid}:{date.isoformat()}>"
    return MailMessage(
        mailbox=mailbox,
        uid=uid,
        message_id=message_id,
        sender=sender,
        subject=subject,
        received_at=date,
        body=_body(msg),
        to=[a.lower() for a in to],
    )
