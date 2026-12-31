"""Italian / English texts."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

LANGUAGES = ("it", "en")
_DIR = Path(__file__).parent


@lru_cache(maxsize=None)
def _load(lang: str) -> dict[str, str]:
    return json.loads((_DIR / f"{lang}.json").read_text(encoding="utf-8"))


def t(lang: str, key: str, **kwargs) -> str:
    lang = lang if lang in LANGUAGES else "it"
    text = _load(lang).get(key) or _load("en").get(key) or key
    return text.format(**kwargs) if kwargs else text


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
    return local.strftime("%d/%m/%Y %H:%M") if lang == "it" else local.strftime("%Y-%m-%d %H:%M")
