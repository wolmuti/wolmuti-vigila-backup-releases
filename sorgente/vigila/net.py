"""TLS context shared by every outgoing connection (IMAP, SMTP, HTTPS)."""
from __future__ import annotations

import ssl
import sys
from pathlib import Path

import certifi

# The packaged program carries its own OpenSSL, which does not know where the
# system keeps its certificates: load ours, then the system's (private CAs).
_SYSTEM_BUNDLES = ("/etc/ssl/certs/ca-certificates.crt", "/etc/pki/tls/certs/ca-bundle.crt", "/etc/ssl/cert.pem")


def tls_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if sys.platform != "win32":
        for path in (certifi.where(), *_SYSTEM_BUNDLES):
            if Path(path).is_file():
                try:
                    ctx.load_verify_locations(path)
                except (ssl.SSLError, OSError):
                    continue
    return ctx
