from vigila.models import Status
from vigila.parsers import parse_message
from vigila.config import StatusRules

from helpers import make_msg

VEEAM_HTML_FAILED = """
<html><head><style>td{font-size:12px}</style></head><body>
<table><tr><td>Backup giornaliero server</td></tr>
<tr><td>Success</td><td>0</td><td>Start time</td><td>01:00:12</td><td>Total size</td><td>412 GB</td></tr>
<tr><td>Warning</td><td>0</td><td>End time</td><td>02:13:58</td><td>Processed</td><td>96 GB</td></tr>
<tr><td>Error</td><td>1</td><td>Duration</td><td>1:13:46</td></tr>
<tr><td>SRV-DC01</td><td>Failed</td><td>Error: Not enough storage space on repository "NAS-Backup"</td></tr>
</table><p>Veeam Backup &amp; Replication 12</p></body></html>
"""


def test_veeam_failed_html():
    msg = make_msg("veeam@studiorossi.example", "[Failed] Backup giornaliero server (1 VMs) 1 failed",
                   VEEAM_HTML_FAILED, html=True)
    r = parse_message(msg)
    assert r.software == "veeam"
    assert r.status == Status.FAILED
    assert r.job_name == "Backup giornaliero server"
    assert "Not enough storage space" in r.summary


def test_veeam_success_and_warning():
    ok = parse_message(make_msg("vbr@x.example", "[Success] SQL gestionale (2 VMs)", "Veeam Backup & Replication\nSuccess 2"))
    assert (ok.software, ok.status, ok.job_name) == ("veeam", Status.OK, "SQL gestionale")
    warn = parse_message(make_msg("vbr@x.example", "[Warning] Agent PC (1 machines) 1 warning",
                                  "Veeam Agent for Microsoft Windows\nWarning: Changed block tracking is disabled"))
    assert warn.status == Status.WARNING
    assert "Changed block tracking" in warn.summary


def test_acronis():
    r = parse_message(make_msg("noreply@acronis.example", "Backup succeeded with warnings",
                               "Acronis Cyber Protect\nMachine: PC-CASSA1\nPlan: Immagine PC cassa"))
    assert (r.software, r.status, r.host, r.job_name) == ("acronis", Status.WARNING, "PC-CASSA1", "Immagine PC cassa")
    r = parse_message(make_msg("noreply@acronis.example", "Backup failed", "Acronis\nDestination is not reachable"))
    assert r.status == Status.FAILED


def test_synology_partial():
    r = parse_message(make_msg("nas@officina.example", "[NAS-OFFICINA] Backup task Cloud-Offsite partially completed",
                               "Hyper Backup on NAS-OFFICINA: backup task Cloud-Offsite partially completed."))
    assert r.software == "synology"
    assert r.status == Status.WARNING
    assert r.host == "NAS-OFFICINA"


def test_proxmox_and_duplicati():
    r = parse_message(make_msg("root@pve01", "vzdump backup status (pve01.lan): backup successful", "VMID 100 ok"))
    assert (r.software, r.status, r.host) == ("proxmox", Status.OK, "pve01.lan")
    r = parse_message(make_msg("d@x", "Duplicati Backup report for Documenti", "ParsedResult: Error\nFailed to connect"))
    assert (r.software, r.status, r.job_name) == ("duplicati", Status.FAILED, "Documenti")


def test_generic_ignores_zero_errors():
    r = parse_message(make_msg("script@srv", "Backup notturno fs01 completato",
                               "Files copied: 1200\nErrors: 0\nWarnings: 0\nFailed: 0"))
    assert (r.software, r.status) == ("generic", Status.OK)


def test_generic_italian():
    assert parse_message(make_msg("s@x", "Backup fallito su fs01", "")).status == Status.FAILED
    assert parse_message(make_msg("s@x", "Backup completato con avvisi", "3 file saltati")).status == Status.WARNING


def test_job_rules_override():
    msg = make_msg("r@x", "Report MBP-GIULIA", "Destination unavailable since yesterday")
    assert parse_message(msg, rules=StatusRules(failed=["Destination unavailable"])).status == Status.FAILED
