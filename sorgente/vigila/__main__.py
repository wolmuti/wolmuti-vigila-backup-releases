"""Command line: `vigila run`, `vigila check`, `vigila test-mailbox`, ..."""
from __future__ import annotations

import argparse
import logging
import logging.handlers
import os
import shutil
import sys
import threading
from pathlib import Path

from . import __version__, runtime


def default_config_path() -> Path:
    if os.environ.get("VIGILA_CONFIG"):
        return Path(os.environ["VIGILA_CONFIG"])
    return runtime.data_dir() / "config.yaml"


def setup_logging(config_path: Path, verbose: bool) -> None:
    level = logging.DEBUG if verbose else logging.INFO
    handlers: list[logging.Handler] = [logging.StreamHandler()] if sys.stderr else []
    log_dir = config_path.parent / "logs"
    try:
        config_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        log_dir.mkdir(exist_ok=True)
        handlers.append(logging.handlers.RotatingFileHandler(
            log_dir / "vigila.log", maxBytes=5_000_000, backupCount=5, encoding="utf-8"))
    except OSError:
        pass
    logging.basicConfig(level=level, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def _load(args):
    from .config import load_config
    from .db import Database
    from .engine import Engine
    cfg = load_config(args.config)
    return Engine(cfg, Database(cfg.database))


def _load_accepted(args):
    from . import wolmuti
    engine = _load(args)
    if not wolmuti.accepted(engine.db):
        sys.exit("Apri la dashboard e accetta le condizioni. / Open the dashboard and accept the terms.")
    return engine


def cmd_run(args) -> int:
    import uvicorn

    from . import wolmuti
    from .config import load_config
    from .store import ConfigStore, create_starter
    from .web.app import create_app
    path = Path(args.config)
    log = logging.getLogger("vigila")
    if not path.exists():
        create_starter(path)
    try:
        port = load_config(path).web.port
        if runtime.portable() and runtime.running(port):
            runtime.open_page(port)
            return 0
        engine = _load(args)
    except ValueError as exc:
        log.error("config.yaml: %s", exc)
        return 1
    cfg = engine.config
    server: uvicorn.Server | None = None

    def quit_program() -> None:
        server.should_exit = True

    server = uvicorn.Server(uvicorn.Config(create_app(engine, ConfigStore(path), quit_program),
                                           host=cfg.web.host, port=cfg.web.port, log_level="warning",
                                           log_config=None, timeout_graceful_shutdown=5))

    def services() -> None:
        while not engine.stopped.wait(60):
            wolmuti.tick(engine.db, engine.lang)

    threading.Thread(target=engine.loop, name="vigila-loop", daemon=True).start()
    threading.Thread(target=services, name="vigila-wolmuti", daemon=True).start()
    log.info("Vigila Backup %s on http://%s:%s", __version__, cfg.web.host, cfg.web.port)
    if runtime.portable():
        print(f"\n  Vigila Backup {__version__} BETA - by wolmuti\n  http://localhost:{cfg.web.port}\n\n"
              "  Lascia aperta questa finestra: chiudendola il controllo si ferma.\n"
              "  Keep this window open: closing it stops the monitoring.\n")
        threading.Thread(target=runtime.wait_and_open, args=(cfg.web.port,), daemon=True).start()
    try:
        server.run()
    finally:
        engine.stop()
    return 0


def cmd_open(args) -> int:
    from .config import load_config
    try:
        port = load_config(args.config).web.port
    except (OSError, ValueError):  # not created yet, or readable only by the service
        port = runtime.DEFAULT_PORT
    if runtime.FROZEN and sys.platform == "darwin" and not runtime.portable():
        return runtime.mac_start(Path(args.config), port)
    runtime.open_page(port)
    return 0


def cmd_check(args) -> int:
    from .i18n import t
    engine = _load_accepted(args)
    errors = engine.poll_mailboxes()
    sent = engine.evaluate()
    lang = engine.config.language
    for v in sorted(engine.views(), key=lambda v: -v.status.severity):
        print(f"{t(lang, 'status.' + v.status.value):<16} {v.job.client} · {v.job.name}")
    for name, err in errors.items():
        print(f"! {name}: {err}", file=sys.stderr)
    print(f"-- {len(sent)} notifiche/notifications")
    return 1 if errors else 0


def cmd_test_mailbox(args) -> int:
    from .mail.imap_reader import ImapError, test_connection
    cfg = _load_accepted(args).config
    rc = 0
    for mb in cfg.mailboxes:
        try:
            folders = test_connection(mb)
            print(f"OK   {mb.name} ({mb.username}) - {len(folders)} folders")
        except ImapError as exc:
            print(f"FAIL {mb.name}: {exc}")
            rc = 1
    return rc


def cmd_test_notify(args) -> int:
    engine = _load_accepted(args)
    errors = engine.test_notification()
    for e in errors:
        print("FAIL", e)
    if not errors:
        print("OK")
    return 1 if errors else 0


def cmd_parse(args) -> int:
    """Show what Vigila Backup understands from saved .eml files (no config needed)."""
    from .mail.message import parse_raw
    from .parsers import parse_message
    for f in args.files:
        msg = parse_raw(Path(f).read_bytes(), mailbox="file", uid=f)
        r = parse_message(msg)
        print(f"{f}\n  from: {msg.sender}\n  subject: {msg.subject}\n  software: {r.software}"
              f"\n  status: {r.status.value}\n  job: {r.job_name}\n  host: {r.host}\n  summary: {r.summary}\n")
    return 0


def cmd_init(args) -> int:
    target = Path(args.config)
    if target.exists():
        print(f"{target} already exists")
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(runtime.resource("config.example.yaml"), target)
    print(f"Created {target}")
    return 0


def _system_libraries() -> None:
    """The browser and other programs we start must use the system libraries, not the packaged ones."""
    if runtime.FROZEN and sys.platform == "linux":
        original = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
        os.environ.pop("LD_LIBRARY_PATH", None)
        if original:
            os.environ["LD_LIBRARY_PATH"] = original


def main(argv: list[str] | None = None) -> int:
    _system_libraries()
    p = argparse.ArgumentParser(prog="vigila", description="Vigila Backup BETA by wolmuti - backup email monitor")
    p.add_argument("--config", "-c", default=str(default_config_path()), help="config.yaml path")
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("run", help="start monitor + web dashboard (default)")
    sub.add_parser("open", help="open the dashboard in the browser")
    sub.add_parser("check", help="read mailboxes once, print status, send due alerts")
    sub.add_parser("test-mailbox", help="try to log in to every mailbox")
    sub.add_parser("test-notify", help="send a test notification to every channel")
    sp = sub.add_parser("parse", help="parse .eml files and show the result")
    sp.add_argument("files", nargs="+")
    sub.add_parser("init", help="create a config.yaml from the example")
    args = p.parse_args(argv)
    cmd = args.cmd or ("open" if runtime.FROZEN and not runtime.portable() else "run")
    if cmd not in ("parse", "init", "open"):
        setup_logging(Path(args.config), args.verbose)
    return {"run": cmd_run, "open": cmd_open, "check": cmd_check, "test-mailbox": cmd_test_mailbox, "test-notify": cmd_test_notify,
            "parse": cmd_parse, "init": cmd_init}[cmd](args)


if __name__ == "__main__":
    sys.exit(main())
