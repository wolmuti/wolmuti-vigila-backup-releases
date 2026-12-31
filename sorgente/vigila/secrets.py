"""Passwords in config.yaml are encrypted with a key kept in a separate file.

The key stays on the same computer (the program must read the mailboxes on its
own): this protects copies of config.yaml, not a computer in someone else's hands.

The format is Fernet (AES-128-CBC with HMAC-SHA256, https://github.com/fernet/spec),
so the passwords saved by the versions before 0.3.0 are still readable.
"""
from __future__ import annotations

import base64
import binascii
import hmac
import os
import struct
import time
from pathlib import Path

from Crypto.Cipher import AES  # nosec B413 - this is pycryptodome, not pyCrypto
from Crypto.Util.Padding import pad, unpad  # nosec B413 - this is pycryptodome, not pyCrypto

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
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _keys(folder: Path, create: bool) -> tuple[bytes, bytes]:
    """The key that signs and the key that encrypts."""
    path = folder / KEY_FILE
    if not path.exists():
        if not create:
            raise SecretError(f"{KEY_FILE} not found")
        write_private(path, base64.urlsafe_b64encode(os.urandom(32)))
    try:
        key = base64.urlsafe_b64decode(path.read_bytes().strip())
    except binascii.Error as exc:
        raise SecretError(f"{KEY_FILE} is damaged") from exc
    if len(key) != 32:
        raise SecretError(f"{KEY_FILE} is damaged")
    return key[:16], key[16:]


def _sign(key: bytes, data: bytes) -> bytes:
    return hmac.new(key, data, "sha256").digest()


def protect(text: str, folder: Path) -> str:
    if text.startswith(PREFIX):
        return text
    sign, encrypt = _keys(folder, create=True)
    iv = os.urandom(16)
    data = b"\x80" + struct.pack(">Q", int(time.time())) + iv
    data += AES.new(encrypt, AES.MODE_CBC, iv).encrypt(pad(text.encode(), 16))
    return PREFIX + base64.urlsafe_b64encode(data + _sign(sign, data)).decode()


def _decrypt(token: str, folder: Path) -> str:
    sign, encrypt = _keys(folder, create=False)
    raw = base64.urlsafe_b64decode(token.encode())
    data, signature = raw[:-32], raw[-32:]
    # the signature is checked before anything else is done with the data
    if len(data) < 41 or data[0] != 0x80 or not hmac.compare_digest(_sign(sign, data), signature):
        raise ValueError(f"wrong {KEY_FILE}")
    return unpad(AES.new(encrypt, AES.MODE_CBC, data[9:25]).decrypt(data[25:]), 16).decode()


def reveal(value, folder: Path):
    """Decrypt every encrypted string inside a YAML structure."""
    if isinstance(value, dict):
        return {k: reveal(v, folder) for k, v in value.items()}
    if isinstance(value, list):
        return [reveal(v, folder) for v in value]
    if isinstance(value, str) and value.startswith(PREFIX):
        try:
            return _decrypt(value[len(PREFIX):], folder)
        except SecretError:
            raise
        except ValueError as exc:
            raise SecretError(f"cannot decrypt a password: {exc}") from exc
    return value
