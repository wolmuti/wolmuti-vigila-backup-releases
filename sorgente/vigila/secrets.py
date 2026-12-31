"""Passwords in config.yaml are encrypted with a key kept in a separate file.

The key stays on the same computer (Vigila Backup must read the mailboxes on its
own): this protects copies of config.yaml, not a computer in someone else's hands.
"""
from __future__ import annotations

import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

PREFIX = "enc:"
KEY_FILE = "vigila.key"


class SecretError(ValueError):
    pass


def write_private(path: Path, data: bytes) -> None:
    """Write a file atomically, readable only by its owner."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.unlink(missing_ok=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _cipher(folder: Path, create: bool) -> Fernet:
    path = folder / KEY_FILE
    if not path.exists():
        if not create:
            raise SecretError(f"{KEY_FILE} not found: write the passwords again")
        write_private(path, Fernet.generate_key())
    return Fernet(path.read_bytes().strip())


def protect(text: str, folder: Path) -> str:
    if text.startswith(PREFIX):
        return text
    return PREFIX + _cipher(folder, create=True).encrypt(text.encode()).decode()


def reveal(value, folder: Path):
    """Decrypt every encrypted string inside a YAML structure."""
    if isinstance(value, dict):
        return {k: reveal(v, folder) for k, v in value.items()}
    if isinstance(value, list):
        return [reveal(v, folder) for v in value]
    if isinstance(value, str) and value.startswith(PREFIX):
        try:
            return _cipher(folder, create=False).decrypt(value[len(PREFIX):].encode()).decode()
        except (InvalidToken, ValueError) as exc:
            raise SecretError(f"cannot decrypt a password: {exc or 'wrong ' + KEY_FILE}") from exc
    return value
