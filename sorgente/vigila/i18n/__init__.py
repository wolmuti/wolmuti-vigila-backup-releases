"""Texts in the five languages of the web site."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

LANGUAGES = {"it": "Italiano", "en": "English", "fr": "Français", "pt": "Português", "es": "Español"}
_DIR = Path(__file__).parent


@lru_cache(maxsize=None)
def _load(lang: str) -> dict[str, str]:
    return json.loads((_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def t(lang: str, key: str, **kwargs) -> str:
    text = _load(lang if lang in LANGUAGES else "en").get(key) or _load("en").get(key) or key
    return text.format(**kwargs) if kwargs else text


@lru_cache(maxsize=1)
def system_locale() -> str:
    """Regional settings of the computer, for example it_IT. Empty if unknown."""
    value = ""
    try:
        if sys.platform == "win32":
            import ctypes
            buf = ctypes.create_unicode_buffer(85)
            ctypes.windll.kernel32.GetSystemDefaultLocaleName(buf, 85)
            value = buf.value
        elif sys.platform == "darwin":
            value = subprocess.run(["/usr/bin/defaults", "read", "-g", "AppleLocale"], capture_output=True,
                                   text=True, timeout=5).stdout
        else:
            value = os.environ.get("LC_ALL") or os.environ.get("LANG") or ""
            for path in ("/etc/locale.conf", "/etc/default/locale"):
                if value in ("", "C", "POSIX", "C.UTF-8") and Path(path).is_file():
                    m = re.search(r'^LANG="?([^"\n]+)', Path(path).read_text(), re.M)
                    value = m.group(1) if m else ""
    except Exception:  # noqa: BLE001 - then English is used
        return ""
    return value.strip()


def system_language() -> str:
    lang = system_locale()[:2].lower()
    return lang if lang in LANGUAGES else "en"


def best_language(accept: str) -> str:
    """The first language of a browser's Accept-Language header that we have, otherwise English."""
    wanted = []
    for i, part in enumerate(accept.split(",")[:20]):
        code, _, q = part.strip().partition(";q=")
        try:
            wanted.append((-float(q or 1), i, code[:2].lower()))
        except ValueError:
            continue
    return next((code for _, _, code in sorted(wanted) if code in LANGUAGES), "en")


def fmt_when(lang: str, dt: datetime | None, tz: ZoneInfo, now: datetime | None = None) -> str:
    if dt is None:
        return t(lang, "today.never")
    local = dt.astimezone(tz)
    today = (now or datetime.now(tz)).astimezone(tz).date()
    hm = local.strftime("%H:%M")
    if local.date() == today:
        return t(lang, "time.today", time=hm)
    if local.date() == today - timedelta(days=1):
        return t(lang, "time.yesterday", time=hm)
    return local.strftime("%Y-%m-%d %H:%M") if lang == "en" else local.strftime("%d/%m/%Y %H:%M")
