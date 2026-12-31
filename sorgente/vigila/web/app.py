"""Web dashboard (FastAPI + Jinja2)."""
from __future__ import annotations

import base64
import secrets
from contextvars import ContextVar
from datetime import datetime
from pathlib import Path
from typing import Callable
from urllib.parse import quote, urlsplit
from zoneinfo import available_timezones

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .. import __version__, runtime, wolmuti
from ..config import DAY_NAMES, LOOPBACK, Job
from ..db import from_iso
from ..demo import demo_engine
from ..engine import Engine, JobView
from ..i18n import LANGUAGES, fmt_when, t
from ..models import Status
from ..store import ConfigStore
from .forms import form_data
from .setup import SOFTWARE, add_setup_routes

HERE = Path(__file__).parent
RECENT = 14  # results drawn next to each job


DEMO_PATHS = ("/jobs", "/unmatched", "/check")
# pages that work before the terms are accepted
OPEN_PATHS = ("/static/", "/lang/", "/health", "/welcome")


def terms_text(lang: str) -> str:
    name = "CONDIZIONI-IT.txt" if lang == "it" else "CONDITIONS-EN.txt"
    return runtime.resource(f"legal/{name}").read_text(encoding="utf-8-sig")


def create_app(engine: Engine, store: ConfigStore | None = None,
               quit_program: Callable[[], None] | None = None) -> FastAPI:
    app = FastAPI(title="Vigila Backup", docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")

    # the example data are shown to who asks for them; the real monitoring goes on
    current: ContextVar[Engine] = ContextVar("engine", default=engine)
    examples: dict[str, Engine] = {}

    def shown() -> Engine:
        return current.get()

    def host_allowed(request: Request) -> bool:
        """Against DNS rebinding: a local dashboard answers only to local names."""
        web = engine.config.web
        if web.host not in LOOPBACK:
            return True  # reachable from the network: name and password are required
        name = urlsplit(f"//{request.headers.get('host', '')}").hostname
        public = urlsplit(web.public_url).hostname if web.public_url else None
        return name in LOOPBACK or (public is not None and name == public)

    def same_site(request: Request) -> bool:
        """Against forms sent by other web sites."""
        origin = request.headers.get("origin")
        if origin:
            return urlsplit(origin).netloc == request.headers.get("host")
        return request.headers.get("sec-fetch-site", "none") in ("same-origin", "none")

    def signed_in(request: Request) -> bool:
        web = engine.config.web
        if not (web.username and web.password):
            return True
        header = request.headers.get("authorization", "")
        if not header.lower().startswith("basic "):
            return False
        try:
            given = base64.b64decode(header[6:])
        except ValueError:
            return False
        return secrets.compare_digest(given, f"{web.username}:{web.password}".encode())

    @app.middleware("http")
    async def guard(request: Request, call_next):
        path = request.url.path
        if not host_allowed(request):
            return Response("Host not allowed", status_code=403)
        if request.method not in ("GET", "HEAD") and not same_site(request):
            return Response("Cross-site request refused", status_code=403)
        if path != "/health" and not signed_in(request):
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="Vigila Backup"'})
        if not path.startswith(OPEN_PATHS) and not wolmuti.accepted(engine.db):
            return RedirectResponse("/welcome", status_code=303)
        if request.cookies.get("demo") and (path == "/" or path.startswith(DEMO_PATHS)):
            lang = lang_of(request)
            if lang not in examples:
                examples[lang] = demo_engine(lang)
            current.set(examples[lang])
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'none'")
        return response

    def lang_of(request: Request) -> str:
        lang = request.cookies.get("lang")
        if lang in LANGUAGES:
            return lang
        if wolmuti.accepted(engine.db):
            return engine.config.language
        # first start: Italian on Italian computers, English on the others
        return "it" if request.headers.get("accept-language", "").lower().startswith("it") else "en"

    def when(lang: str, dt: datetime | None) -> str:
        return fmt_when(lang, dt, shown().config.timezone, shown().clock())

    def detail(lang: str, v: JobView) -> str:
        rep = v.last_report
        if v.status == Status.MISSING:
            return t(lang, "today.expected_by", when=when(lang, v.expected_by))
        if not rep:
            return t(lang, "today.no_report")
        return rep.get("summary") or rep.get("subject") or ""

    def decorate(lang: str, v: JobView) -> JobView:
        rep = v.last_report
        v.when = when(lang, from_iso(rep["received_at"])) if rep else t(lang, "today.never")
        v.detail = detail(lang, v)
        software = v.job.software.lower()
        v.software = t(lang, f"software.{software}") if software in SOFTWARE else v.job.software
        v.recent = [{"status": r["status"], "text": t(lang, "status." + r["status"]),
                     "when": when(lang, from_iso(r["received_at"]))}
                    for r in reversed(shown().db.reports_for(v.job.key, RECENT))]
        v.next = when(lang, v.next_expected) if v.next_expected else ""
        now = shown().clock()
        v.muted = t(lang, "today.muted", when=when(lang, v.muted_until)) if v.muted_until and v.muted_until > now else ""
        return v

    def render(request: Request, name: str, page: str, status: int = 200, **ctx) -> HTMLResponse:
        lang = lang_of(request)
        return templates.TemplateResponse(request, name, {
            "lang": lang, "page": page, "_": lambda key, **kw: t(lang, key, **kw),
            "mailbox_errors": shown().db.get_meta("mailbox_errors", {}) or {},
            "version": __version__, "update": wolmuti.available_update(engine.db), "demo": shown() is not engine,
            "editable": store is not None and shown() is engine,
            "accepted": wolmuti.accepted(engine.db),
            "unmatched_count": len(shown().db.unmatched(500)),
            **ctx,
        }, status_code=status)

    def job_or_404(key: str) -> Job:
        job = shown().config.job(key)
        if not job:
            raise HTTPException(404)
        return job

    @app.get("/", response_class=HTMLResponse)
    def today(request: Request):
        lang = lang_of(request)
        views = [decorate(lang, v) for v in shown().views()]
        problems = sorted([v for v in views if v.status.is_problem], key=lambda v: -v.status.severity)
        fine = [v for v in views if not v.status.is_problem]
        counts = {s.value: sum(1 for v in views if v.status == s) for s in Status}
        last = shown().db.get_meta("last_check")
        return render(request, "today.html", "today", problems=problems, fine=fine, counts=counts, refresh=True,
                      last_check=when(lang, from_iso(last)) if last else t(lang, "today.never"),
                      mailbox_count=len(shown().config.mailboxes))

    @app.get("/jobs", response_class=HTMLResponse)
    def jobs(request: Request):
        lang = lang_of(request)
        groups: dict[str, list[JobView]] = {}
        for v in shown().views():
            groups.setdefault(v.job.client, []).append(decorate(lang, v))
        return render(request, "jobs.html", "jobs", groups=sorted(groups.items()),
                      disabled=[j for j in shown().config.jobs if not j.enabled])

    def schedule_text(lang: str, job: Job) -> str:
        s = job.schedule
        if not s:
            return t(lang, "job.no_schedule")
        if s.every_hours:
            return t(lang, "sched.every", hours=s.every_hours)
        if s.days == DAY_NAMES:
            days = t(lang, "sched.daily")
        elif s.days == DAY_NAMES[:5]:
            days = t(lang, "sched.weekdays")
        else:
            days = ", ".join(t(lang, f"days.{d}") for d in s.days)
        return f"{days} {t(lang, 'sched.by', time=s.deadline.strftime('%H:%M'), tol=s.tolerance_minutes)}"

    def match_text(job: Job) -> str:
        m = job.match
        parts = []
        if m.senders:
            parts.append(" / ".join(m.senders))
        if m.subject_contains:
            parts.append("«" + "» / «".join(m.subject_contains) + "»")
        if m.body_contains:
            parts.append("«" + "» / «".join(m.body_contains) + "»")
        if m.job_name:
            parts.append(f"job: {m.job_name}")
        if m.host:
            parts.append(f"host: {m.host}")
        if m.mailboxes:
            parts.append(", ".join(m.mailboxes))
        return " + ".join(parts)

    @app.get("/jobs/{client}/{name}", response_class=HTMLResponse)
    def job_detail(request: Request, client: str, name: str):
        lang = lang_of(request)
        job = job_or_404(f"{client}/{name}")
        v = decorate(lang, shown().view(job))
        history = [{"when": when(lang, from_iso(r["received_at"])), "status": r["status"],
                    "summary": r["summary"], "subject": r["subject"]} for r in shown().db.reports_for(job.key, 30)]
        events = [{"when": when(lang, from_iso(e["ts"])), "message": e["message"]}
                  for e in shown().db.events(20, job.key)]
        return render(request, "job.html", "jobs", v=v, last=v.last_report, history=history, events=events,
                      schedule_text=schedule_text(lang, job), match_text=match_text(job))

    @app.post("/jobs/{client}/{name}/ack")
    def ack(client: str, name: str):
        job = job_or_404(f"{client}/{name}")
        shown().ack(job.key)
        return RedirectResponse(f"/jobs/{job.key}", status_code=303)

    @app.post("/jobs/{client}/{name}/mute")
    def mute(client: str, name: str):
        job = job_or_404(f"{client}/{name}")
        shown().mute(job.key, 24)
        return RedirectResponse(f"/jobs/{job.key}", status_code=303)

    @app.post("/jobs/{client}/{name}/unmute")
    def unmute(client: str, name: str):
        job = job_or_404(f"{client}/{name}")
        shown().mute(job.key, None)
        return RedirectResponse(f"/jobs/{job.key}", status_code=303)

    @app.get("/unmatched", response_class=HTMLResponse)
    def unmatched(request: Request):
        lang = lang_of(request)
        rows = [{**dict(r), "when": when(lang, from_iso(r["received_at"]))} for r in shown().db.unmatched(200)]
        return render(request, "unmatched.html", "unmatched", rows=rows)

    @app.get("/welcome", response_class=HTMLResponse)
    def welcome(request: Request):
        if wolmuti.accepted(engine.db):
            return RedirectResponse("/", status_code=303)
        return render(request, "welcome.html", "welcome", terms=terms_text(lang_of(request)))

    @app.post("/welcome")
    def accept_terms(request: Request, form=Depends(form_data)):
        if not (form.get("accept") and form.get("clauses")):
            return RedirectResponse("/welcome", status_code=303)
        if store:
            def first_choices(raw: dict) -> None:
                raw.setdefault("language", lang_of(request))
                zone = str(form.get("timezone") or "")
                if "timezone" not in raw and zone in available_timezones():
                    raw["timezone"] = zone
            engine.reload(store.update(first_choices))
        wolmuti.accept(engine.db, usage_stats=bool(form.get("usage")))
        engine.check_now()
        return RedirectResponse("/", status_code=303)

    @app.post("/welcome/refuse", response_class=HTMLResponse)
    def refuse_terms(request: Request):
        if wolmuti.accepted(engine.db):
            return RedirectResponse("/", status_code=303)
        page = render(request, "closed.html", "welcome", title="closed.refused", text="closed.refused_text")
        if quit_program:
            quit_program()
        return page

    @app.post("/demo")
    def demo(form=Depends(form_data)):
        response = RedirectResponse("/", status_code=303)
        if form.get("on"):
            response.set_cookie("demo", "1", samesite="lax", httponly=True)
        else:
            response.delete_cookie("demo")
        return response

    @app.post("/quit", response_class=HTMLResponse)
    def quit_page(request: Request):
        if not (quit_program and runtime.can_quit()):
            raise HTTPException(404)
        if not runtime.portable():
            runtime.mac_forget()
        page = render(request, "closed.html", "settings", title="closed.stopped", text="closed.stopped_text")
        quit_program()
        return page

    @app.get("/settings", response_class=HTMLResponse)
    def settings(request: Request, message: str | None = None, ok: int = 0):
        cfg = engine.config
        return render(request, "settings.html", "settings", cfg=cfg, message=message, ok=bool(ok),
                      config_path=str(cfg.source or ""), stats=wolmuti.state(engine.db),
                      can_quit=bool(quit_program and runtime.can_quit()))

    @app.post("/settings/statistics")
    def statistics(form=Depends(form_data)):
        wolmuti.set_statistics(engine.db, bool(form.get("install")), bool(form.get("usage")))
        return RedirectResponse("/settings", status_code=303)

    @app.post("/settings/update")
    def update(request: Request):
        lang = lang_of(request)
        try:
            newer = wolmuti.check_update(engine.db)
        except Exception as exc:  # noqa: BLE001 - no network, site not available...
            return RedirectResponse(f"/settings?message={quote(t(lang, 'update.failed', error=exc))}", status_code=303)
        msg = t(lang, "update.available", version=newer["version"]) if newer else t(lang, "update.none")
        return RedirectResponse(f"/settings?ok=1&message={quote(msg)}", status_code=303)

    @app.get("/license", response_class=HTMLResponse)
    def license_page(request: Request):
        third = runtime.resource("THIRD-PARTY.txt")
        return render(request, "license.html", "settings", terms=terms_text(lang_of(request)),
                      third=third.read_text(encoding="utf-8") if third.is_file() else "")

    def hidden_values() -> list[str]:
        cfg = engine.config
        values = [m.password for m in cfg.mailboxes] + [cfg.web.password]
        for ch in cfg.notifications.channels:
            values += [ch.options.get(k) for k in ("password", "bot_token", "webhook_url")]
        return [v for v in values if v]

    def current_log() -> str:
        return wolmuti.log_tail(engine.config.source.parent if engine.config.source else None, hidden_values())

    def support_page(request: Request, status: int = 200, **ctx) -> HTMLResponse:
        return render(request, "support.html", "support", status, email=wolmuti.EMAIL, log=current_log(),
                      **{"values": {}, "error": None, "sent": None, "text": None, **ctx})

    @app.get("/support", response_class=HTMLResponse)
    def support(request: Request):
        return support_page(request)

    @app.post("/support", response_class=HTMLResponse)
    def send_support(request: Request, form=Depends(form_data)):
        lang = lang_of(request)
        values = {k: str(form.get(k) or "").strip()[:10_000] for k in ("kind", "message", "name", "email", "log")}
        if len(values["message"]) < 5:
            return support_page(request, 400, values=values, error=t(lang, "support.too_short"))
        report = wolmuti.compose(values["kind"], values["message"], values["name"], values["email"], lang,
                                 current_log() if values["log"] else "")
        try:
            number = wolmuti.send_report(report)
        except Exception as exc:  # noqa: BLE001
            return support_page(request, 502, values=values, error=t(lang, "support.failed", error=exc),
                                text=f"{report['oggetto']}\n\n{report['testo']}")
        return support_page(request, sent=t(lang, "support.sent") + (f" (n. {number})" if number else ""))

    @app.post("/settings/test")
    def settings_test(request: Request):
        lang = lang_of(request)
        errors = engine.test_notification()
        if errors:
            msg = t(lang, "settings.test_failed", error="; ".join(errors))
            return RedirectResponse(f"/settings?message={quote(msg)}", status_code=303)
        return RedirectResponse(f"/settings?ok=1&message={quote(t(lang, 'settings.test_sent'))}", status_code=303)

    @app.post("/check")
    def check():
        shown().check_now()
        return RedirectResponse("/", status_code=303)

    @app.get("/lang/{code}")
    def set_lang(code: str, next: str = "/"):
        if code not in LANGUAGES:
            raise HTTPException(404)
        target = next if next.startswith("/") and not next.startswith(("//", "/\\")) else "/"
        resp = RedirectResponse(target, status_code=303)
        resp.set_cookie("lang", code, max_age=60 * 60 * 24 * 365, samesite="lax")
        return resp

    @app.get("/health")
    def health():
        return {"app": "vigila-backup", "version": __version__, "status": "ok",
                "last_check": engine.db.get_meta("last_check")}

    if store:
        add_setup_routes(app, engine, store, render, lang_of)

    return app
