"""Where the program is installed, where its data live, how it starts by itself."""
from __future__ import annotations

import json
import os
import plistlib
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__

FROZEN = bool(getattr(sys, "frozen", False))
AGENT = "com.wolmuti.vigilabackup"
DEFAULT_PORT = 8420


def program_dir() -> Path:
    return Path(sys.executable).resolve().parent


def portable() -> bool:
    return FROZEN and (program_dir() / "portable.txt").exists()


def resource(name: str) -> Path:
    """Files shipped with the program (works with PyInstaller too)."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base / name


def data_dir() -> Path:
    if portable():
        return program_dir() / "Vigila Backup - dati"
    if sys.platform == "win32":
        return Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Vigila Backup"
    if FROZEN and sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Vigila Backup"
    if FROZEN:
        return Path("/var/lib/vigila-backup")
    return Path(".")


def can_quit() -> bool:
    """True when the person runs the program themselves, not the system."""
    return portable() or (FROZEN and sys.platform == "darwin")


def running(port: int) -> str | None:
    """Version of the Vigila Backup answering on this port."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}/health", timeout=2) as r:
            data = json.load(r)
        return data.get("version") if data.get("app") == "vigila-backup" else None
    except Exception:  # noqa: BLE001
        return None


def open_page(port: int) -> None:
    url = f"http://localhost:{port}/"
    if sys.platform != "darwin":
        webbrowser.open(url)
        return
    # webbrowser passes through AppleScript and can hang: macOS would then ignore the next double click on the icon
    try:
        subprocess.run(["/usr/bin/open", url], capture_output=True, timeout=15)
    except subprocess.TimeoutExpired:
        pass


def wait_and_open(port: int, seconds: int = 40) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if running(port):
            open_page(port)
            return True
        time.sleep(0.5)
    return False


# -- macOS: a LaunchAgent of the signed-in user ----------------------------------
def _agent_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{AGENT}.plist"


def _launchctl(*args: str) -> int:
    return subprocess.run(["/bin/launchctl", *args], capture_output=True).returncode


def mac_dialog(text: str) -> None:
    script = "on run argv\ndisplay dialog (item 1 of argv) with title \"Vigila Backup\" buttons {\"OK\"} default button 1\nend run"
    subprocess.run(["/usr/bin/osascript", "-e", script, text], capture_output=True)


def mac_start(config: Path, port: int) -> int:
    exe = Path(sys.executable).resolve()
    if "/AppTranslocation/" in str(exe) or str(exe).startswith("/Volumes/"):
        mac_dialog("Trascina Vigila Backup nella cartella Applicazioni e aprilo da lì.\n\n"
                   "Drag Vigila Backup to the Applications folder and open it from there.")
        return 1
    plist = plistlib.dumps({
        "Label": AGENT, "ProgramArguments": [str(exe), "--config", str(config), "run"], "RunAtLoad": True,
        "KeepAlive": {"SuccessfulExit": False}, "ThrottleInterval": 30, "ProcessType": "Background"})
    path = _agent_path()
    current = path.read_bytes() if path.exists() else b""
    if running(port) != __version__ or current != plist:
        domain = f"gui/{os.getuid()}"
        _launchctl("bootout", f"{domain}/{AGENT}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(plist)
        for _ in range(10):  # bootout may take a moment
            if _launchctl("bootstrap", domain, str(path)) == 0:
                break
            time.sleep(1)
    if wait_and_open(port):
        return 0
    mac_dialog(f"Vigila Backup non si è avviato. Registro: {config.parent / 'logs' / 'vigila.log'}\n\n"
               "Vigila Backup did not start: see the log file above.")
    return 1


def mac_forget() -> None:
    """Stop starting at login. The caller then exits by itself."""
    _agent_path().unlink(missing_ok=True)
