"""Notification channels: email (SMTP), Telegram, Microsoft Teams."""
from __future__ import annotations

import json
import logging
import smtplib
import urllib.request
from dataclasses import dataclass, field
from email.message import EmailMessage
from html import escape

from .. import __version__, errors
from ..config import Channel
from ..net import tls_context

log = logging.getLogger(__name__)

SIGNATURE = f"Wolmuti Vigila Backup {__version__} BETA · wolmuti.com"

# kind -> event name used in the channel's `events` filter
KIND_EVENT = {
    "failed": "failed",
    "missing": "missing",
    "warning": "warning",
    "digest": "warning",
    "resolved": "resolved",
    "unmatched": "failed",
    # always sent: they concern the program itself or were asked for
    "test": None,
    "mailbox": None,
    "mailbox_ok": None,
    "report": None,
}
RED, YELLOW, GREEN, BLUE = "#A32A15", "#8A3A00", "#1F7A4D", "#155C96"
COLORS = {"failed": RED, "missing": RED, "unmatched": RED, "mailbox": RED, "warning": YELLOW, "digest": YELLOW,
          "resolved": GREEN, "mailbox_ok": GREEN, "test": BLUE, "report": BLUE}
TEAMS_STYLE = {"failed": "attention", "missing": "attention", "unmatched": "attention", "warning": "warning",
               "digest": "warning", "resolved": "good", "test": "accent", "report": "accent",
               "mailbox": "attention", "mailbox_ok": "good"}


@dataclass
class Alert:
    kind: str                 # failed | missing | warning | digest | resolved | unmatched | test | mailbox | mailbox_ok | report
    title: str
    lines: list[str] = field(default_factory=list)
    link: str | None = None
    link_label: str = "Wolmuti Vigila Backup"
    job_key: str | None = None

    def text(self) -> str:
        out = [self.title, *self.lines]
        if self.link:
            out.append(self.link)
        return "\n".join(out)


def _post_json(url: str, payload: dict, timeout: int = 20) -> None:
    if not url.startswith("https://"):
        raise ValueError("https://")
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as resp:  # nosec B310 - https only
        if resp.status >= 300:
            raise RuntimeError(f"HTTP {resp.status}")


def send_email(opts: dict, alert: Alert) -> None:
    msg = EmailMessage()
    msg["Subject"] = alert.title if not alert.lines else f"{alert.title}: {alert.lines[0]}"
    msg["From"] = opts["from"]
    msg["To"] = ", ".join(opts["to"])
    msg.set_content(f"{alert.text()}\n\n-- \n{SIGNATURE}\n")
    color = COLORS.get(alert.kind, "#0B1F3A")
    body = "".join(f"<p style='margin:4px 0'>{escape(line)}</p>" for line in alert.lines)
    link = (f"<p style='margin-top:16px'><a href='{escape(alert.link)}' style='color:#155C96'>"
            f"{escape(alert.link_label)}</a></p>") if alert.link else ""
    msg.add_alternative(
        f"<div style='font-family:Inter,Segoe UI,Arial,sans-serif;font-size:14px;color:#0B1F3A'>"
        f"<div style='border-top:4px solid {color};padding-top:10px;font-weight:700;color:{color}'>"
        f"{escape(alert.title)}</div>{body}{link}"
        f"<p style='margin-top:20px;font-size:12px;color:#4F5B70'>{SIGNATURE}</p></div>",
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


def wants(channel: Channel, kind: str) -> bool:
    event = KIND_EVENT.get(kind, kind)
    return event is None or event in channel.events


def dispatch(channels: list[Channel], alert: Alert, lang: str = "en") -> list[str]:
    """Send to every channel subscribed to this kind of alert. Returns error messages."""
    failed = []
    for ch in channels:
        if not wants(ch, alert.kind):
            continue
        try:
            SENDERS[ch.type](ch.options, alert)
        except Exception as exc:  # noqa: BLE001 - one broken channel must not stop the others
            log.exception("notification via %s failed", ch.name)
            # the address of a webhook or a bot is a secret: never show or save it
            detail = str(exc)
            for key in ("bot_token", "webhook_url", "password"):
                if ch.options.get(key):
                    detail = detail.replace(str(ch.options[key]), "***")
            failed.append(f"{ch.name}: {errors.explain(lang, {'kind': errors.kind_of(exc), 'detail': detail})}")
    return failed
