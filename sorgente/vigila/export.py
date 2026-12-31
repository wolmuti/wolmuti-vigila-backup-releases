"""All the data of the user in open formats: CSV, JSON and YAML in one .zip, without passwords."""
from __future__ import annotations

import csv
import io
import json
import zipfile

import yaml

from .engine import Engine
from .store import SECRET_KEYS


def _cell(value) -> str:
    """A spreadsheet runs cells that start like a formula, and mails are written by others."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def _csv(rows: list[dict], columns: list[str]) -> bytes:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    writer.writerows([_cell(r.get(c)) for c in columns] for r in rows)
    return out.getvalue().encode("utf-8-sig")


def _without_secrets(value):
    if isinstance(value, dict):
        return {k: _without_secrets(v) for k, v in value.items() if k not in SECRET_KEYS}
    return [_without_secrets(v) for v in value] if isinstance(value, list) else value


def export_zip(engine: Engine, raw_config: dict) -> bytes:
    mails = [dict(r) for r in engine.db.all_reports()]
    alerts = [dict(r) for r in engine.db.events(1_000_000)]
    jobs = [{"client": v.job.client, "job": v.job.name, "key": v.job.key, "computer": v.job.host, "system": v.job.os,
             "software": v.job.software, "status": v.status.value,
             "last_mail": v.last_report["received_at"] if v.last_report else None} for v in engine.views()]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows, columns in (
                ("jobs", jobs, ["client", "job", "key", "computer", "system", "software", "status", "last_mail"]),
                ("mails", mails, ["id", "received_at", "mailbox", "sender", "subject", "status", "software", "job_key",
                                  "job_name", "host", "summary", "body"]),
                ("alerts", alerts, ["ts", "kind", "job_key", "message", "delivery"])):
            z.writestr(f"{name}.csv", _csv(rows, columns))
            z.writestr(f"{name}.json", json.dumps(rows, ensure_ascii=False, indent=1))
        z.writestr("settings.yaml", yaml.safe_dump(_without_secrets(raw_config), allow_unicode=True, sort_keys=False))
    return out.getvalue()
