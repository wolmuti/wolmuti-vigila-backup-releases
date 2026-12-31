"""Notification channels: email (SMTP), Telegram, Microsoft Teams."""
from __future__ import annotations

import json
import logging
import smtplib
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from html import escape

from .. import __version__
from ..config import Channel
from ..net import tls_context

log = logging.getLogger(__name__)

SIGNATURE = f"Vigila Backup {__version__} BETA · by wolmuti · wolmuti.com"

# kind -> event name used in the channel's `events` filter
KIND_EVENT = {
    "failed": "failed",
    "missing": "missing",
    "warning": "warning",
    "digest": "warning",
    "resolved": "resolved",
    "unmatched": "failed",
    "test": "test",
}
COLORS = {"failed": "#DC2626", "missing": "#DC2626", "unmatched": "#DC2626", "warning": "#CA8A04",
          "digest": "#CA8A04", "resolved": "#16A34A", "test": "#1D4ED8"}
TEAMS_STYLE = {"failed": "attention", "missing": "attention", "unmatched": "attention", "warning": "warning",
               "digest": "warning", "resolved": "good", "test": "accent"}


@dataclass
class Alert:
    kind: str                 # failed | missing | warning | digest | resolved | unmatched | test
    title: str
    lines: list[str] = field(default_factory=list)
    link: str | None = None
    link_label: str = "Vigila Backup"
    job_key: str | None = None

    def text(self) -> str:
        out = [self.title, *self.lines]
        if self.link:
            out.append(self.link)
        return "\n".join(out)


def _post_json(url: str, payload: dict, timeout: int = 20) -> None:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as resp:  # noqa: S310 - URL comes from the admin's config
        if resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status}")


def send_email(opts: dict, alert: Alert) -> None:
    msg = EmailMessage()
    msg["Subject"] = alert.title if not alert.lines else f"{alert.title}: {alert.lines[0]}"
    msg["From"] = opts["from"]
    msg["To"] = ", ".join(opts["to"])
    msg.set_content(f"{alert.text()}\n\n-- \n{SIGNATURE}\n")
    color = COLORS.get(alert.kind, "#0F172A")
    body = "".join(f"<p style='margin:4px 0'>{escape(line)}</p>" for line in alert.lines)
    link = (f"<p style='margin-top:16px'><a href='{escape(alert.link)}' style='color:#1D4ED8'>"
            f"{escape(alert.link_label)}</a></p>") if alert.link else ""
    msg.add_alternative(
        f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#0F172A'>"
        f"<div style='border-top:4px solid {color};padding-top:10px;font-weight:700;color:{color}'>"
        f"{escape(alert.title)}</div>{body}{link}"
        f"<p style='margin-top:20px;font-size:12px;color:#475569'>{SIGNATURE}</p></div>",
        subtype="html",
    )
    host, port = opts["smtp_host"], int(opts.get("smtp_port", 587))
    security = str(opts.get("security", "starttls")).lower()
    ctx = tls_context()
    if security == "ssl":
        server = smtplib.SMTP_SSL(host, port, context=ctx, timeout=30)
    else:
        server = smtplib.SMTP(host, port, timeout=30)
        if security == "starttls":
            server.starttls(context=ctx)
    try:
        if opts.get("username"):
            server.login(opts["username"], opts.get("password") or "")
        server.send_message(msg)
    finally:
        server.quit()


def send_telegram(opts: dict, alert: Alert) -> None:
    lines = [f"<b>{escape(alert.title)}</b>", *(escape(x) for x in alert.lines)]
    if alert.link:
        lines.append(f'<a href="{escape(alert.link)}">{escape(alert.link_label)}</a>')
    _post_json(
        f"https://api.telegram.org/bot{opts['bot_token']}/sendMessage",
        {"chat_id": opts["chat_id"], "text": "\n".join(lines), "parse_mode": "HTML",
         "disable_web_page_preview": True},
    )


def send_teams(opts: dict, alert: Alert) -> None:
    """Adaptive card for a Teams Workflows (Power Automate) webhook."""
    body = [{"type": "TextBlock", "text": alert.title, "weight": "Bolder", "size": "Medium",
             "color": TEAMS_STYLE.get(alert.kind, "default"), "wrap": True}]
    body += [{"type": "TextBlock", "text": line, "wrap": True, "spacing": "Small"} for line in alert.lines]
    card = {"type": "AdaptiveCard", "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
            "version": "1.4", "body": body}
    if alert.link:
        card["actions"] = [{"type": "Action.OpenUrl", "title": alert.link_label, "url": alert.link}]
    _post_json(opts["webhook_url"], {"type": "message", "attachments": [
        {"contentType": "application/vnd.microsoft.card.adaptive", "contentUrl": None, "content": card}]})


SENDERS = {"email": send_email, "telegram": send_telegram, "teams": send_teams}


def dispatch(channels: list[Channel], alert: Alert) -> list[str]:
    """Send to every channel subscribed to this kind of alert. Returns error messages."""
    event = KIND_EVENT.get(alert.kind, alert.kind)
    errors = []
    for ch in channels:
        if event != "test" and event not in ch.events:
            continue
        try:
            SENDERS[ch.type](ch.options, alert)
        except Exception as exc:  # noqa: BLE001 - one broken channel must not stop the others
            log.exception("notification via %s failed", ch.name)
            errors.append(f"{ch.name}: {exc}")
    return errors
