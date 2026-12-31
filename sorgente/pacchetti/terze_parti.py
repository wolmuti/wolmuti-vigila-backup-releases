"""Scrive THIRD-PARTY.txt con versioni e licenze dei componenti inclusi nel programma.

Uso: python pacchetti/terze_parti.py   (nell'ambiente con cui si compila)
"""
import re
import ssl
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LICENSE_NAME = re.compile(r"(licen[cs]e|copying|notice|authors)", re.I)


def needed(name: str, seen: dict) -> dict:
    """Il pacchetto e tutto ciò da cui dipende, esclusi gli extra."""
    key = re.sub(r"[-_.]+", "-", name).lower()
    if key in seen:
        return seen
    try:
        dist = metadata.distribution(name)
    except metadata.PackageNotFoundError:
        return seen  # dipendenza di un altro sistema o di un'altra versione di Python
    seen[key] = dist
    for req in dist.requires or []:
        if "extra ==" not in req:
            needed(re.match(r"[A-Za-z0-9_.-]+", req)[0], seen)
    return seen


def python_license() -> str:
    for base in (Path(sys.base_prefix), Path(sys.base_prefix) / "lib" / f"python3.{sys.version_info[1]}",
                 Path(sys.base_prefix) / "Resources"):
        for name in ("LICENSE.txt", "LICENSE"):
            if (base / name).is_file():
                return (base / name).read_text(encoding="utf-8", errors="replace")
    import builtins
    import site  # noqa: F401 - aggiunge license()
    printer = getattr(builtins, "license")
    printer._Printer__setup()
    return "\n".join(printer._Printer__lines)


def main() -> None:
    dists = needed("vigila", {})
    dists.pop("vigila")
    needed("pyinstaller", tools := {})
    parts = ["VIGILA BACKUP by wolmuti", "Componenti di terze parti / Third-party components", "",
             "Ogni componente resta soggetto alla propria licenza. / Each component remains under its own license.",
             "certifi (MPL 2.0) è incluso senza modifiche; il sorgente è su / is included unmodified; source at "
             "https://github.com/certifi/python-certifi", ""]

    def add(title: str, text: str) -> None:
        parts.extend(["=" * 78, title, "=" * 78, text.strip(), ""])

    add(f"Python {sys.version.split()[0]} - https://www.python.org", python_license())
    add(f"{ssl.OPENSSL_VERSION} - https://www.openssl.org", "Apache License 2.0 - https://www.openssl.org/source/license.html")
    add("SQLite - https://www.sqlite.org", "Public domain")
    dists["pyinstaller"] = tools["pyinstaller"]
    missing = []
    for _, dist in sorted(dists.items()):
        meta = dist.metadata
        label = meta.get("License-Expression") or meta.get("License") or ", ".join(
            c.split(" :: ")[-1] for c in meta.get_all("Classifier") or [] if c.startswith("License"))
        files = [f for f in dist.files or [] if ".dist-info" in str(f) and LICENSE_NAME.search(Path(str(f)).name)
                 or ".dist-info/licenses/" in str(f).replace("\\", "/")]
        texts = [dist.locate_file(f).read_text(encoding="utf-8", errors="replace") for f in files]
        if not texts and not label:
            missing.append(meta["Name"])
        first = (label or "").strip().splitlines()
        add(f"{meta['Name']} {meta['Version']} - {first[0][:80] if first else ''}", "\n\n".join(texts) or label)
    if missing:
        sys.exit(f"Licenza non trovata: {', '.join(missing)}")
    (ROOT / "THIRD-PARTY.txt").write_text("\n".join(parts), encoding="utf-8")
    print(f"THIRD-PARTY.txt: {len(dists) + 3} componenti")


if __name__ == "__main__":
    main()
