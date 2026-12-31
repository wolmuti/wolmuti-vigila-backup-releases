"""Parser base class and the keyword engine shared by all parsers."""
from __future__ import annotations

import re

from ..models import MailMessage, ParseResult, Status

# Keywords in Italian, English, French, Portuguese and Spanish. Order matters: failed beats warning beats ok.
FAILED_WORDS = [
    r"\bfailed\b", r"\bfailure\b", r"\berror\b", r"\berrors\b", r"\bunsuccessful\b", r"\bfatal\b",
    r"\baborted\b", r"\bnot completed\b", r"\bcould not\b", r"\bunable to\b",
    r"\bfallit[oaie]\b", r"\berrore\b", r"\berrori\b", r"\bnon riuscit[oa]\b", r"\binterrott[oa]\b",
    r"\bnon completat[oa]\b", r"\bnon è stato possibile\b",
    r"\béchec\b", r"\béchou[ée]e?s?\b", r"\berreurs?\b", r"\binterrompue?\b", r"\bnon terminée?\b", r"\bimpossible de\b",
    r"\bfalhou\b", r"\bfalha\b", r"\bfalhad[oa]\b", r"\berros?\b", r"\binterrompid[oa]\b", r"\bnão concluíd[oa]\b",
    r"\bfallid[oa]\b", r"\bfalló\b", r"\bfallo\b", r"\berrores\b", r"\binterrumpid[oa]\b", r"\bno completad[oa]\b",
]
WARNING_WORDS = [
    r"\bwarnings?\b", r"\bpartially\b", r"\bpartial\b", r"\bcompleted with warnings\b", r"\bskipped\b",
    r"\battenzione\b", r"\bavvis[oi]\b", r"\bparzialmente\b", r"\bavvertiment[oi]\b", r"\bsaltat[oi]\b",
    r"\bavertissements?\b", r"\bpartielle?(ment)?\b", r"\bignorée?s\b", r"\bavisos?\b", r"\bparcial(mente)?\b",
    r"\bignorad[oa]s\b", r"\badvertencias?\b", r"\bomitid[oa]s\b",
]
OK_WORDS = [
    r"\bsuccess\b", r"\bsuccessful(ly)?\b", r"\bsucceeded\b", r"\bcompleted\b", r"\bok\b", r"\bfinished\b",
    r"\bcompletat[oa]\b", r"\briuscit[oa]\b", r"\bcon successo\b", r"\bterminat[oa]\b",
    r"\bréussie?\b", r"\bterminée?\b", r"\bavec succès\b", r"\bconcluíd[oa]\b", r"\bcom (sucesso|êxito)\b",
    r"\bcompletad[oa]\b", r"\bcon éxito\b", r"\bcorrectamente\b", r"\bfinalizad[oa]\b",
]

# Phrases that contain a "bad" word but mean "nothing bad happened".
NEGATIONS = [
    r"\b(?:errors?|failed|failures?|warnings?|errori|avvisi|falliti)\s*[:=]?\s*0\b",
    r"\b0\s+(?:errors?|failed|failures?|warnings?|errori|avvisi|falliti)\b",
    r"\bno (?:errors?|failures?|warnings?)\b",
    r"\bnessun (?:errore|avviso)\b",
    r"\bwithout (?:errors?|warnings?)\b",
    r"\bsenza errori\b",
    r"\b(?:erreurs?|avertissements?|erros?|avisos?|errores|advertencias?)\s*[:=]?\s*0\b",
    r"\b0\s+(?:erreurs?|avertissements?|erros?|avisos?|errores|advertencias?)\b",
    r"\baucune? (?:erreur|avertissement)\b", r"\bsans (?:erreurs?|avertissements?)\b",
    r"\bnenhum (?:erro|aviso)\b", r"\bsem (?:erros?|avisos?)\b",
    r"\bning[uú]n (?:error|aviso)\b", r"\bninguna advertencia\b", r"\bsin (?:errores|avisos|advertencias)\b",
]


def _clean(text: str) -> str:
    text = text.lower()
    for pat in NEGATIONS:
        text = re.sub(pat, " ", text)
    return text


def _has(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text) for p in patterns)


def keyword_status(
    subject: str,
    body: str,
    extra_failed: list[str] | None = None,
    extra_warning: list[str] | None = None,
    extra_ok: list[str] | None = None,
) -> Status:
    """Guess the status from subject first, then from the body."""
    failed = [re.escape(w.lower()) for w in (extra_failed or [])] + FAILED_WORDS
    warning = [re.escape(w.lower()) for w in (extra_warning or [])] + WARNING_WORDS
    ok = [re.escape(w.lower()) for w in (extra_ok or [])] + OK_WORDS
    for text in (_clean(subject), _clean(body)):
        if _has(text, failed):
            return Status.FAILED
        if _has(text, warning):
            return Status.WARNING
        if _has(text, ok):
            return Status.OK
    return Status.UNKNOWN


def first_line_matching(body: str, patterns: list[str], limit: int = 300) -> str:
    for line in body.splitlines():
        low = _clean(line)
        if any(re.search(p, low) for p in patterns):
            return line.strip()[:limit]
    return ""


class Parser:
    """A parser recognises the mails of one backup software."""

    name = "base"
    label = "Base"

    def detect(self, msg: MailMessage) -> bool:  # pragma: no cover - abstract
        raise NotImplementedError

    def parse(self, msg: MailMessage) -> ParseResult:  # pragma: no cover - abstract
        raise NotImplementedError

    @staticmethod
    def problem_summary(body: str, status: Status) -> str:
        if status == Status.FAILED:
            return first_line_matching(body, FAILED_WORDS)
        if status == Status.WARNING:
            return first_line_matching(body, WARNING_WORDS)
        return ""
