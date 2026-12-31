"""Read and change config.yaml from the dashboard."""
from __future__ import annotations

import copy
import shutil
import threading
from pathlib import Path
from typing import Callable

import yaml

from .config import Config, parse_config, slugify
from .secrets import protect, write_private

HEADER = ("# Vigila Backup BETA by wolmuti\n"
          "# File scritto dal programma: si modifica dalla pagina Impostazioni, oppure a mano e poi riavviando.\n"
          "# Written by the program: change it from the Settings page, or by hand and then restart.\n")
STARTER = {"web": {"host": "127.0.0.1", "port": 8420}, "mailboxes": [], "clients": [],
           "notifications": {"remind_every_hours": 12, "notify_resolved": True, "warning_digest_time": "08:30",
                             "channels": []}}
SECRET_KEYS = ("password", "bot_token", "webhook_url")


def create_starter(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    write_private(path, _dump(STARTER))


def _dump(raw: dict) -> bytes:
    return (HEADER + yaml.safe_dump(raw, allow_unicode=True, sort_keys=False)).encode("utf-8")


class ConfigStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = threading.Lock()

    def raw(self) -> dict:
        return yaml.safe_load(self.path.read_text(encoding="utf-8")) or {}

    def update(self, change: Callable[[dict], None]) -> Config:
        """Apply `change` to the file. Nothing is written if the result is not valid."""
        with self._lock:
            old = self.raw()
            raw = copy.deepcopy(old)
            change(raw)
            folder = self.path.parent
            cfg = parse_config(raw, base_dir=folder, source=self.path)
            self._encrypt(raw, folder)
            if raw != old:
                backup = self.path.with_name(self.path.name + ".bak")
                shutil.copy2(self.path, backup)
                backup.chmod(0o600)
                write_private(self.path, _dump(raw))
            return cfg

    @staticmethod
    def _encrypt(raw: dict, folder: Path) -> None:
        places = [*(raw.get("mailboxes") or []), *((raw.get("notifications") or {}).get("channels") or []),
                  raw.get("web") or {}]
        for place in places:
            for key in SECRET_KEYS:
                if place.get(key):
                    place[key] = protect(str(place[key]), folder)


# -- changes used by the pages --------------------------------------------------
def section(raw: dict, *names: str) -> list:
    """The list at raw[a][b]..., created if missing or empty."""
    for name in names[:-1]:
        raw[name] = raw = raw.get(name) or {}
    raw[names[-1]] = items = raw.get(names[-1]) or []
    return items


def find_job(raw: dict, key: str) -> tuple[dict, dict] | None:
    for client in raw.get("clients") or []:
        for job in client.get("jobs") or []:
            if f"{slugify(str(client['name']))}/{slugify(str(job['name']))}" == key:
                return client, job
    return None


def delete_job(raw: dict, key: str) -> None:
    found = find_job(raw, key)
    if found:
        client, job = found
        client["jobs"].remove(job)
        if not client["jobs"]:
            raw["clients"].remove(client)


def put_job(raw: dict, old_key: str | None, client_name: str, job: dict) -> None:
    clients = section(raw, "clients")
    found = find_job(raw, old_key) if old_key else None
    if found and slugify(str(found[0]["name"])) == slugify(client_name):
        jobs = found[0]["jobs"]
        jobs[jobs.index(found[1])] = job
        return
    if found:
        delete_job(raw, old_key)
    for client in clients:
        if slugify(str(client["name"])) == slugify(client_name):
            section(client, "jobs").append(job)
            return
    clients.append({"name": client_name, "jobs": [job]})
