"""Parser registry."""
from __future__ import annotations

from ..config import StatusRules
from ..models import MailMessage, ParseResult, Status
from .vendors import (
    AcronisParser,
    DuplicatiParser,
    GenericParser,
    ProxmoxParser,
    SynologyParser,
    VeeamParser,
    WindowsServerBackupParser,
)

PARSERS = [
    VeeamParser(),
    AcronisParser(),
    SynologyParser(),
    ProxmoxParser(),
    DuplicatiParser(),
    WindowsServerBackupParser(),
]
GENERIC = GenericParser()
BY_NAME = {p.name: p for p in PARSERS + [GENERIC]}


def parse_message(msg: MailMessage, software: str | None = None, rules: StatusRules | None = None) -> ParseResult:
    """Parse with the parser forced by the job (`software`) or the first that recognises the mail.

    Job-specific keywords (`rules`) always win over the parser's opinion.
    """
    parser = BY_NAME.get((software or "").lower())
    if parser is None:
        parser = next((p for p in PARSERS if p.detect(msg)), GENERIC)
    result = GENERIC.parse(msg, rules) if parser is GENERIC else parser.parse(msg)
    if rules and (rules.failed or rules.warning or rules.ok):
        text = (msg.subject + "\n" + msg.body).lower()
        for status, words in ((Status.FAILED, rules.failed), (Status.WARNING, rules.warning), (Status.OK, rules.ok)):
            if any(w.lower() in text for w in words):
                result.status = status
                break
    return result


__all__ = ["parse_message", "PARSERS", "BY_NAME"]
