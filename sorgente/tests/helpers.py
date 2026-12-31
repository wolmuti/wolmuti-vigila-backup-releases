from __future__ import annotations

from datetime import datetime, timezone
from email.message import EmailMessage
from email.utils import format_datetime

from vigila.mail.message import parse_raw


def make_raw(sender: str, subject: str, body: str, date: datetime | None = None, html: bool = False,
             msgid: str | None = None) -> bytes:
    m = EmailMessage()
    m["From"] = sender
    m["To"] = "backup@msp.example"
    m["Subject"] = subject
    m["Date"] = format_datetime(date or datetime(2026, 12, 13, 2, 14, tzinfo=timezone.utc))
    m["Message-ID"] = msgid or f"<{abs(hash((sender, subject, body, str(date))))}@test>"
    if html:
        m.set_content("see html")
        m.add_alternative(body, subtype="html")
    else:
        m.set_content(body)
    return bytes(m)


def make_msg(sender: str, subject: str, body: str = "", date: datetime | None = None, mailbox: str = "mb1",
             html: bool = False, msgid: str | None = None):
    return parse_raw(make_raw(sender, subject, body, date, html, msgid), mailbox=mailbox, uid="1")
