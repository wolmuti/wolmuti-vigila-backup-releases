"""Example data: invented customers and mails, read by the real parsers. Kept only in memory."""
from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from .config import parse_config
from .db import Database
from .engine import Engine
from .models import MailMessage

VEEAM_OK = ("[Success] {job} (3 VMs)", "Veeam Backup & Replication\nStart time: 01:30:11\nDuration: 0:41:07\n"
            "Total size: 1.2 TB\nTransferred: 38.4 GB\nStatus: Success")
VEEAM_WARN = ("[Warning] {job} (3 VMs) 1 warning", "Veeam Backup & Replication\nTransferred: 41.0 GB\n"
              "Warning: Changed block tracking is disabled, the whole disk was read")
VEEAM_FAIL = ("[Failed] {job} (3 VMs) 1 failed", "Veeam Backup & Replication\nProcessed: 2 of 3 VMs\n"
              "Error: Not enough free space on repository NAS01: 84 GB required, 12 GB available")
SYNO_OK = ("[NAS-UFFICI] Backup task \"{job}\" completed", "Synology Hyper Backup\nBackup task \"{job}\" completed.")
PROX_OK = ("vzdump backup status (pve01): backup successful", "INFO: Finished Backup of VM 101 (00:06:44)")
ACRO_OK = ("Acronis Cyber Protect: backup succeeded", "Plan: {job}\nMachine: PC-CONTABILITA\nStatus: Succeeded")
ACRO_WARN = ("Acronis Cyber Protect: backup completed with warnings",
             "Plan: {job}\nMachine: PC-CONTABILITA\n14 files were skipped because they were in use")
DUPL_OK = ("Duplicati Backup report for {job}", "ParsedResult: Success\nExaminedFiles: 48211")
RSYNC_OK = ("{job}: backup completato", "rsync terminato senza errori, 1.204 file copiati")
RSYNC_FAIL = ("{job}: errore", "Errore: disco di destinazione non collegato (/mnt/usb)")

# customer, job, computer, system, software, sender, hour of the mail, usual mail, {days ago: mail or None}
JOBS = [
    ("Studio Legale Aurora", "Server gestionale", "SRV-AURORA", "Windows Server 2022", "veeam", "2:16", VEEAM_OK,
     {0: VEEAM_FAIL, 6: VEEAM_WARN}),
    ("Studio Legale Aurora", "Archivio pratiche", "NAS-AURORA", "Synology DSM 7", "synology", "3:05", SYNO_OK, {}),
    ("Officine Bellomonte", "NAS produzione", "NAS-UFFICI", "Synology DSM 7", "synology", "3:41", SYNO_OK, {0: None}),
    ("Officine Bellomonte", "Macchine virtuali", "pve01", "Proxmox VE 8", "proxmox", "4:20", PROX_OK, {}),
    ("Farmacia del Ponte", "Gestionale farmacia", "SRV-PONTE", "Windows Server 2019", "veeam", "1:54", VEEAM_OK,
     {0: VEEAM_WARN, 1: VEEAM_WARN}),
    ("Farmacia del Ponte", "PC contabilità", "PC-CONTABILITA", "Windows 11", "acronis", "5:10", ACRO_OK,
     {4: ACRO_WARN}),
    ("Grafica Lunaria", "iMac studio", "IMAC-STUDIO", "macOS", "duplicati", "6:12", DUPL_OK, {9: None}),
    ("Grafica Lunaria", "Server Linux", "srv-lunaria", "Debian 12", "generic", "0:35", RSYNC_OK, {3: RSYNC_FAIL}),
]


def demo_config(language: str, timezone_name: str = "Europe/Rome") -> dict:
    clients: dict[str, list] = {}
    for client, job, host, system, software, *_ in JOBS:
        clients.setdefault(client, []).append({
            "name": job, "host": host, "os": system, "software": software,
            "match": {"senders": [f"{host.lower()}@example.com"]},
            "schedule": {"days": "daily", "deadline": "07:30"}})
    return {
        "language": language, "timezone": timezone_name, "database": ":memory:",
        "mailboxes": [{"name": "backup@example.com", "host": "imap.example.com", "username": "backup@example.com",
                       "password": "-"}],
        "clients": [{"name": c, "jobs": jobs} for c, jobs in clients.items()],
        "notifications": {"warning_digest_time": "08:30", "channels": []}}


def demo_engine(language: str, timezone_name: str = "Europe/Rome") -> Engine:
    zone = ZoneInfo(timezone_name)
    now = datetime.now(zone)
    morning = datetime.combine(now.date(), time(9, 12), tzinfo=zone)
    if morning > now:
        morning -= timedelta(days=1)
    cfg = parse_config(demo_config(language, timezone_name))
    engine = Engine(cfg, Database(":memory:"), fetcher=lambda m, s: iter(()), notifier=lambda c, a: [],
                    clock=lambda: morning)
    for job in cfg.jobs:  # monitored since before the first mail
        engine.db.set_meta(f"job_created:{job.key}", (morning - timedelta(days=30)).astimezone(timezone.utc).isoformat())
    for days_ago in range(14, -1, -1):
        for n, (_, job, host, _, _, hour, usual, others) in enumerate(JOBS):
            mail = others.get(days_ago, usual)
            if mail is None:
                continue
            hh, mm = map(int, hour.split(":"))
            at = datetime.combine(morning.date() - timedelta(days=days_ago), time(hh, mm), tzinfo=zone)
            engine.ingest(MailMessage("backup@example.com", "", f"<demo-{n}-{days_ago}>", f"{host.lower()}@example.com",
                                      mail[0].format(job=job), at, mail[1].format(job=job)))
    engine.ingest(MailMessage("backup@example.com", "", "<demo-new>", "veeam@nuovocliente.example",
                              "[Success] Server contabilità (1 VMs)", morning - timedelta(hours=5), VEEAM_OK[1]))
    engine.evaluate()
    return engine
