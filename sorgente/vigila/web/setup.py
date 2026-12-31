"""Pages that change the configuration: mailboxes, alert channels, jobs, general settings."""
from __future__ import annotations

import copy
import re
import secrets
from urllib.parse import parse_qsl, urlsplit
from zoneinfo import available_timezones

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from .. import errors
from ..config import DAY_NAMES, LOOPBACK, MICROSOFT, ConfigError, Mailbox, _as_list, _parse_days, slugify
from ..engine import Engine
from ..i18n import LANGUAGES, t
from ..mail import microsoft
from ..mail.imap_reader import ImapError, test_connection
from ..store import ConfigStore, delete_job, find_job, put_job, section
from .forms import FormError, form_data, lines, number, put, text

EVENTS = ("failed", "missing", "warning", "resolved")
SOFTWARE = ("veeam", "acronis", "synology", "proxmox", "duplicati", "wsb", "generic")
SECRET_OF = {"email": "password", "telegram": "bot_token", "teams": "webhook_url"}


def keep_secret(form, old: dict, new: dict, key: str, same_server: bool, required: bool = True) -> None:
    """An empty password field keeps the saved one, but never sends it to another server or user."""
    value = text(form, key)
    if value:
        new[key] = value
        new.pop(f"{key}_env", None)
    elif old.get(key) or old.get(f"{key}_env"):
        if not same_server:
            raise FormError("form.password_again")
    elif required:
        raise FormError("form.required")


def read_mailbox(form, old: dict) -> dict:
    new = copy.deepcopy(old)
    new["name"] = text(form, "name") or text(form, "username", required=True)
    new["host"] = text(form, "host", required=True)
    new["ssl"] = bool(form.get("ssl"))
    new["port"] = number(form, "port", 1, 65535, 993 if new["ssl"] else 143)
    new["username"] = text(form, "username", required=True)
    new["folders"] = lines(form, "folders") or ["INBOX"]
    new.pop("folder", None)
    same = all(new[k] == old.get(k) for k in ("host", "username")) and new["ssl"] == old.get("ssl", True)
    keep_secret(form, old, new, "password", same)
    return new


def read_microsoft(form, old: dict) -> dict:
    new = copy.deepcopy(old)
    new["type"] = MICROSOFT
    new["name"] = text(form, "name", required=True)
    for key in ("shared", "client_id", "tenant"):
        put(new, key, text(form, key))
    if "client_id" not in new and not microsoft.CLIENT_ID:
        raise FormError("form.required")
    if not re.fullmatch(r"([0-9a-fA-F-]{36})?", new.get("client_id", "")):
        raise FormError("microsoft.client_id_wrong")
    if not re.fullmatch(r"[A-Za-z0-9.-]*", new.get("tenant", "")):
        raise FormError("microsoft.tenant_wrong")
    new["folders"] = lines(form, "folders") or ["INBOX"]
    new.pop("folder", None)
    new.setdefault("key", slugify(str(old.get("name") or "")))
    if not old or any(new.get(k) != old.get(k) for k in ("shared", "client_id", "tenant")):
        new["key"] = secrets.token_hex(8)  # another application or mailbox: a new access is needed
        new.pop("username", None)
    return new


def read_channel(form, old: dict, kind: str) -> dict:
    new = copy.deepcopy(old)
    new["type"] = kind
    new["name"] = text(form, "name") or kind
    if kind == "email":
        new["smtp_host"] = text(form, "smtp_host", required=True)
        new["security"] = text(form, "security")
        if new["security"] not in ("starttls", "ssl", "none"):
            raise FormError("form.required")
        new["smtp_port"] = number(form, "smtp_port", 1, 65535, 465 if new["security"] == "ssl" else 587)
        put(new, "username", text(form, "username"))
        new["from"] = text(form, "from", required=True)
        new["to"] = [x.strip() for x in re.split(r"[,;\s]+", text(form, "to", required=True)) if x.strip()]
        same = all(new.get(k) == old.get(k) for k in ("smtp_host", "username")) and \
            new["security"] == old.get("security", "starttls")
        if new.get("username"):
            keep_secret(form, old, new, "password", same)
        else:
            new.pop("password", None)
            new.pop("password_env", None)
    else:
        if kind == "telegram":
            new["chat_id"] = text(form, "chat_id", required=True)
        keep_secret(form, old, new, SECRET_OF[kind], True)
        url = text(form, "webhook_url")
        if kind == "teams" and url and not url.startswith("https://"):
            raise FormError("form.https")
    events = [e for e in EVENTS if form.get(f"event_{e}")]
    if not events:
        raise FormError("form.events")
    new["events"] = events
    return new


def read_job(form, old: dict) -> tuple[str, dict]:
    client = text(form, "client", required=True)
    new = copy.deepcopy(old)
    new["name"] = text(form, "name", required=True)
    for key in ("host", "os"):
        put(new, key, text(form, key))
    software = text(form, "software")
    if software and software not in SOFTWARE:
        raise FormError("form.required")
    put(new, "software", software)
    match = new["match"] = dict(new.get("match") or {})
    match.pop("sender", None)
    match.pop("software", None)
    for key in ("senders", "subject_contains", "body_contains"):
        put(match, key, lines(form, key))
    if not any(match.get(k) for k in ("senders", "subject_contains", "body_contains", "job_name", "host")):
        raise FormError("form.no_rule")
    kind = text(form, "when")
    if kind == "never":
        new.pop("schedule", None)
    elif kind == "hours":
        new["schedule"] = {"every_hours": number(form, "every_hours", 1, 24 * 60, 24)}
    else:
        days = {"daily": "daily", "weekdays": "weekdays"}.get(kind) or [d for d in DAY_NAMES if form.get(f"day_{d}")]
        deadline = text(form, "deadline")
        if not days:
            raise FormError("form.days")
        if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", deadline):
            raise FormError("form.time")
        new["schedule"] = {"days": days, "deadline": deadline,
                           "tolerance_minutes": number(form, "tolerance", 0, 1440, 30)}
    rules = {k: lines(form, f"words_{k}") for k in ("failed", "warning", "ok")}
    put(new, "rules", {k: v for k, v in rules.items() if v})
    new["enabled"] = bool(form.get("enabled"))
    return client, new


def job_values(client: str, job: dict) -> dict:
    """What the job form shows."""
    match, sched = job.get("match") or {}, job.get("schedule") or {}
    days = _parse_days(sched.get("days"), "") if sched else list(DAY_NAMES)
    kind = "daily" if job == {} else "never" if not sched else "hours" if sched.get("every_hours") else \
        "daily" if days == DAY_NAMES else "weekdays" if days == DAY_NAMES[:5] else "days"
    return {"client": client, "name": job.get("name", ""), "host": job.get("host", ""), "os": job.get("os", ""),
            "software": job.get("software") or match.get("software") or "",
            "senders": "\n".join(_as_list(match.get("senders") or match.get("sender"))),
            "subject_contains": "\n".join(_as_list(match.get("subject_contains"))),
            "body_contains": "\n".join(_as_list(match.get("body_contains"))),
            "when": kind, **{f"day_{d}": d in days for d in DAY_NAMES},
            "deadline": str(sched.get("deadline", "08:00")), "tolerance": sched.get("tolerance_minutes", 30),
            "every_hours": sched.get("every_hours") or 24,
            **{f"words_{k}": "\n".join(_as_list((job.get("rules") or {}).get(k))) for k in ("failed", "warning", "ok")},
            "enabled": job.get("enabled", True)}


def add_setup_routes(app: FastAPI, engine: Engine, store: ConfigStore, render, lang_of, done) -> None:
    def error_text(request: Request, exc: Exception) -> str:
        lang = lang_of(request)
        if isinstance(exc, FormError):
            return t(lang, exc.key, **exc.kwargs)
        if str(exc).startswith(("duplicate", "mailboxes: names")):
            return t(lang, "form.duplicate")
        return t(lang, "error.config", detail=exc)

    def item(items: list, index: str) -> dict:
        if index == "new":
            return {}
        if not index.isdigit() or int(index) >= len(items):
            raise HTTPException(404)
        return items[int(index)]

    def check_unchanged(form, old: dict, index: str) -> None:
        """The list may have changed in another window: never overwrite a different item."""
        if index != "new" and text(form, "original") != str(old.get("name") or old.get("username") or old.get("type")):
            raise FormError("form.changed")

    # -- mailboxes and channels -----------------------------------------------
    def items_of(raw: dict, what: str) -> list:
        return section(raw, "mailboxes") if what == "mailbox" else section(raw, "notifications", "channels")

    def item_page(request: Request, what: str, index: str, values: dict, kind: str = "", error=None):
        page = "microsoft" if what == "mailbox" and kind == MICROSOFT else what
        return render(request, f"{page}.html", "settings", 400 if error else 200, index=index, v=values, kind=kind,
                      events=EVENTS, error=error, original=text(values, "original"),
                      own_app=not microsoft.CLIENT_ID)

    def mailbox_done(request: Request, mb: Mailbox) -> RedirectResponse:
        try:
            if mb.kind == MICROSOFT:
                microsoft.test_connection(mb, engine.accounts)
            else:
                test_connection(mb)
        except (ImapError, OSError, ValueError) as exc:
            return done(request, "mailbox.saved_failed", ok=False, name=mb.name,
                        error=errors.explain(lang_of(request), exc))
        still = engine.db.get_meta("mailbox_errors", {}) or {}
        engine.db.set_meta("mailbox_errors", {k: v for k, v in still.items() if k != mb.name})
        return done(request, "mailbox.saved_ok", name=mb.name)

    @app.get("/settings/{what}/{index}", response_class=HTMLResponse)
    def edit_item(request: Request, what: str, index: str, type: str = "email"):  # noqa: A002
        if what not in ("mailbox", "channel"):
            raise HTTPException(404)
        old = item(items_of(store.raw(), what), index)
        kind = old.get("type", type)
        if kind not in SECRET_OF and not (what == "mailbox" and kind in ("imap", MICROSOFT)):
            raise HTTPException(404)
        v = {k: x for k, x in old.items() if k not in SECRET_OF.values()}
        v["original"] = old.get("name") or old.get("username") or old.get("type") or ""
        if what == "mailbox":
            v.update(ssl=old.get("ssl", True), port=old.get("port", 993 if old.get("ssl", True) else 143),
                     folders="\n".join(_as_list(old.get("folders") or old.get("folder") or "INBOX")),
                     key=engine.config.mailboxes[int(index)].key if old else "")
        else:
            v["to"] = ", ".join(_as_list(old.get("to")))
            v.update({f"event_{e}": e in (_as_list(old.get("events")) or EVENTS) for e in EVENTS})
        return item_page(request, what, index, v, kind)

    @app.post("/settings/{what}/{index}", response_class=HTMLResponse)
    def save_item(request: Request, what: str, index: str, form=Depends(form_data)):
        if what not in ("mailbox", "channel"):
            raise HTTPException(404)
        kind = text(form, "type")
        if what == "channel" and kind not in SECRET_OF:
            raise HTTPException(404)

        def change(raw: dict) -> None:
            items = items_of(raw, what)
            nonlocal kind
            old = item(items, index)
            if old:
                kind = old.get("type", kind if what == "channel" else "imap")
            check_unchanged(form, old, index)
            if form.get("delete") and index != "new":
                items.remove(old)
                return
            if what == "channel":
                new = read_channel(form, old, kind)
            else:
                new = read_microsoft(form, old) if kind == MICROSOFT else read_mailbox(form, old)
            if index == "new":
                items.append(new)
            else:
                items[int(index)] = new

        before = {m.key for m in engine.config.mailboxes if m.kind == MICROSOFT}
        try:
            cfg = store.update(change)
        except (FormError, ConfigError) as exc:
            return item_page(request, what, index, dict(form), kind, error_text(request, exc))
        for key in before - {m.key for m in cfg.mailboxes}:
            engine.accounts.forget(key)
        engine.reload(cfg)
        if form.get("delete"):
            return done(request, "form.deleted")
        if what == "mailbox":
            mb = cfg.mailboxes[-1 if index == "new" else int(index)]
            if mb.kind == MICROSOFT and not engine.accounts.signed_in(mb):
                return RedirectResponse(f"/microsoft?mailbox={mb.key}", status_code=303)
            return mailbox_done(request, mb)
        return done(request, "form.saved")

    # -- Microsoft 365 ------------------------------------------------------------
    def microsoft_page(request: Request, key: str, error=None) -> HTMLResponse:
        mb = next((m for m in engine.config.mailboxes if m.kind == MICROSOFT and m.key == key), None)
        if not mb:
            raise HTTPException(404)
        # Microsoft accepts http only towards localhost, on any port
        local = request.url.hostname in LOOPBACK
        port = (request.url.port or 80) if local else engine.config.web.port
        address = engine.accounts.start(mb, f"http://localhost:{port}{microsoft.RETURN_PATH}")
        return render(request, "microsoft_signin.html", "settings", 400 if error else 200, mb=mb, address=address,
                      local=local, error=error, mailbox_errors={})  # signing in is what solves them

    def microsoft_answer(request: Request, answer: dict) -> RedirectResponse:
        try:
            mb, who = engine.accounts.finish(engine.config.mailboxes, answer)
        except (ImapError, OSError, ValueError) as exc:
            return done(request, "microsoft.failed", ok=False, error=errors.explain(lang_of(request), exc))

        def remember(raw: dict) -> None:
            for m, saved in zip(section(raw, "mailboxes"), engine.config.mailboxes, strict=False):
                if saved.key == mb.key and saved.kind == MICROSOFT and who:
                    m["username"] = who

        engine.reload(store.update(remember))
        return mailbox_done(request, mb)

    @app.get("/microsoft", response_class=HTMLResponse)
    def microsoft_signin(request: Request, mailbox: str):
        return microsoft_page(request, mailbox)

    @app.get(microsoft.RETURN_PATH)
    def microsoft_return(request: Request):
        return microsoft_answer(request, dict(request.query_params))

    @app.post("/microsoft")
    def microsoft_pasted(request: Request, mailbox: str, form=Depends(form_data)):
        """The dashboard was opened from another computer: the person pastes the address reached at the end."""
        answer = dict(parse_qsl(urlsplit(text(form, "address")).query))
        if not answer.get("state"):
            return microsoft_page(request, mailbox, t(lang_of(request), "microsoft.paste_wrong"))
        return microsoft_answer(request, answer)

    # -- general ----------------------------------------------------------------
    @app.get("/general", response_class=HTMLResponse)
    def general(request: Request):
        cfg, n = engine.config, engine.config.notifications
        return general_page(request, {
            "language": cfg.language, "timezone": cfg.timezone.key, "poll": cfg.poll_interval_minutes,
            "remind": n.remind_every_hours, "resolved": n.notify_resolved, "unmatched": n.notify_unmatched_failures,
            "report": n.daily_report_time.strftime("%H:%M") if n.daily_report_time else "",
            "digest": n.warning_digest_time.strftime("%H:%M") if n.warning_digest_time else ""})

    def general_page(request: Request, values: dict, error=None):
        return render(request, "general.html", "settings", 400 if error else 200, v=values, error=error,
                      zones=sorted(z for z in available_timezones() if "/" in z and not z.startswith("Etc/")))

    @app.post("/general", response_class=HTMLResponse)
    def save_general(request: Request, form=Depends(form_data)):
        def change(raw: dict) -> None:
            if text(form, "language") not in LANGUAGES or text(form, "timezone") not in available_timezones():
                raise FormError("form.required")
            digest, report = text(form, "digest"), text(form, "report")
            if not all(re.fullmatch(r"(([01]\d|2[0-3]):[0-5]\d)?", x) for x in (digest, report)):
                raise FormError("form.time")
            raw["language"], raw["timezone"] = text(form, "language"), text(form, "timezone")
            raw["poll_interval_minutes"] = number(form, "poll", 1, 1440, 5)
            section(raw, "notifications", "channels")
            n = raw["notifications"]
            n["remind_every_hours"] = number(form, "remind", 0, 720, 12)
            n["notify_resolved"] = bool(form.get("resolved"))
            n["notify_unmatched_failures"] = bool(form.get("unmatched"))
            put(n, "warning_digest_time", digest)
            put(n, "daily_report_time", report)

        try:
            engine.reload(store.update(change))
        except (FormError, ConfigError) as exc:
            return general_page(request, dict(form), error_text(request, exc))
        return done(request, "form.saved")

    # -- jobs ---------------------------------------------------------------------
    def job_page(request: Request, key: str, values: dict, error=None):
        return render(request, "job_form.html", "jobs", 400 if error else 200, key=key, v=values, error=error,
                      days=DAY_NAMES, software=SOFTWARE,
                      clients=[c["name"] for c in store.raw().get("clients") or []])

    @app.get("/edit-job", response_class=HTMLResponse)
    def edit_job(request: Request, key: str = "", mail: int = 0):
        if key:
            found = find_job(store.raw(), key)
            if not found:
                raise HTTPException(404)
            return job_page(request, key, job_values(str(found[0]["name"]), found[1]))
        values = job_values("", {})
        rep = engine.db.report(mail) if mail else None
        if rep:  # start from a mail not recognised yet
            subject = re.sub(r"^\s*(\[[^\]]*\]\s*)+", "", rep["subject"])
            known = rep["job_name"] if (rep["job_name"] or "").lower() in rep["subject"].lower() else None
            values.update(name=rep["job_name"] or "", host=rep["host"] or "", senders=rep["sender"],
                          software=rep["software"] if rep["software"] in SOFTWARE else "",
                          subject_contains=known or subject)
        return job_page(request, "", values)

    @app.post("/edit-job", response_class=HTMLResponse)
    def save_job(request: Request, key: str = "", form=Depends(form_data)):
        new_key = ""

        def change(raw: dict) -> None:
            nonlocal new_key
            found = find_job(raw, key) if key else None
            if key and not found:
                raise FormError("form.changed")
            if form.get("delete") and key:
                delete_job(raw, key)
                return
            client, job = read_job(form, found[1] if found else {})
            new_key = f"{slugify(client)}/{slugify(job['name'])}"
            if new_key != key and find_job(raw, new_key):
                raise FormError("form.duplicate")
            put_job(raw, key or None, client, job)

        try:
            cfg = store.update(change)
        except (FormError, ConfigError) as exc:
            return job_page(request, key, dict(form), error_text(request, exc))
        if key and new_key and new_key != key:
            engine.db.rename_job(key, new_key)
        engine.reload(cfg)
        if not new_key:
            return RedirectResponse("/jobs", status_code=303)
        return RedirectResponse(f"/jobs/{new_key}" if form.get("enabled") else "/jobs", status_code=303)
