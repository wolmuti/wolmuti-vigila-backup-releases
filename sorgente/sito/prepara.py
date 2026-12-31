"""Prepara ciò che serve a wolmuti.com per una versione: demo, pagine in cinque lingue, voce del modulo «Software wolmuti».

Uso: python sito/prepara.py ../v<versione>
La cartella deve contenere già i file della versione. Scrive <cartella>/demo e sito/pronti.
"""
import datetime
import html
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI.parent))

from fastapi.testclient import TestClient  # noqa: E402

from vigila import __version__, runtime, wolmuti  # noqa: E402
from vigila.demo import demo_config, demo_engine  # noqa: E402
from vigila.i18n import LANGUAGES, t  # noqa: E402
from vigila.store import ConfigStore, _dump  # noqa: E402
from vigila.web.app import create_app  # noqa: E402
from vigila.web.md import render  # noqa: E402

NOME = "wolmuti-vigila-backup"
REPO = "wolmuti/wolmuti-vigila-backup-releases"
TESTI = json.loads((QUI / "testi.json").read_text(encoding="utf-8"))
SITO = "https://wolmuti.com"


def nome_pagina(lang: str, indirizzo: str) -> str:
    u = urlsplit(indirizzo)
    pulito = re.sub(r"[^a-z0-9]+", "-", f"{u.path} {u.query}".lower()).strip("-")
    return f"{lang}-{pulito or 'index'}.html"


def demo(cartella: Path) -> None:
    shutil.rmtree(cartella, ignore_errors=True)
    assets = cartella / "assets"
    assets.mkdir(parents=True)
    static = QUI.parent / "vigila/web/static"
    for f in (static / "logo.png", static / "logo-scuro.png", static / "app.js", *(static / "font").glob("*.woff2"),
              QUI / "demo.js", QUI / "scegli.js"):
        shutil.copy(f, assets)
    (assets / "style.css").write_text((static / "style.css").read_text(encoding="utf-8").replace("url(font/", "url("),
                                      encoding="utf-8")
    shutil.copy(runtime.resource("THIRD-PARTY.txt"), cartella)
    for lang in LANGUAGES:
        engine = demo_engine(lang)
        wolmuti.accept(engine.db, False)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.yaml"
            path.write_bytes(_dump(demo_config(lang)))
            web = TestClient(create_app(engine, ConfigStore(path)), base_url="http://localhost:8420")
            web.cookies.set("lang", lang)
            da_fare, fatte = ["/", "/log?show=problems", "/log?show=unsent"], set()
            while da_fare:
                via = da_fare.pop()
                if via in fatte:
                    continue
                fatte.add(via)
                r = web.get(via)
                assert r.status_code == 200, via
                pagina, altre = statica(lang, r.text)
                da_fare += altre
                (cartella / nome_pagina(lang, via)).write_text(pagina, encoding="utf-8")
    (cartella / "index.html").write_text(
        '<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
        '<meta name="robots" content="noindex"><title>Wolmuti Vigila Backup BETA - demo</title>'
        '<script src="assets/scegli.js"></script></head><body><noscript>'
        + " · ".join(f'<a href="{x}-index.html" lang="{x}">{n}</a>' for x, n in LANGUAGES.items())
        + "</noscript></body></html>\n", encoding="utf-8")


def statica(lang: str, testo: str) -> tuple[str, list[str]]:
    altre = []

    def link(m: re.Match) -> str:
        via = html.unescape(m[1])
        if via.startswith("/static/") or via.startswith("http://localhost:8420/static/"):
            return f'{m[0].split("=")[0]}="assets/{Path(urlsplit(via).path).name}"'
        via, _, punto = via.partition("#")
        altre.append(via)
        return f'href="{nome_pagina(lang, via)}{"#" + punto if punto else ""}"'
    testo = re.sub(r'<link rel="icon"[^>]*>', '<link rel="icon" href="assets/logo.png"><meta name="robots" content="noindex">', testo)
    testo = re.sub(r'(?:href|src)="((?:http://localhost:8420)?/[^"]*)"', link, testo)
    testo = testo.replace('action="/lang"', 'data-demo="language"').replace('action="/log"', 'data-demo="log"')
    testo = testo.replace('action="/settings/theme"', 'data-demo="theme"').replace("<code></code>", "<code>config.yaml</code>")
    testo = re.sub(r' (?:form)?action="/[^"]*"', "", testo)
    avviso = (f'<div class="notice info demo" id="avviso-demo" tabindex="-1" role="status"><span>{html.escape(t(lang, "demo.web"))}</span>'
              f'<a class="btn" href="{SITO}/{lang}/{TESTI[lang]["slug"]}/">{html.escape(t(lang, "update.page"))}</a></div>')
    testo = testo.replace('<main id="main" tabindex="-1">', '<main id="main" tabindex="-1">\n' + avviso)
    testo = re.sub(r'data-refresh="1"', "", testo)
    return testo.replace("</body>", '<script src="assets/demo.js"></script>\n</body>'), altre


def voce(cartella: Path) -> dict:
    """La voce «vigila-backup» da incollare in Software wolmuti, Impostazioni."""
    inizio, file = f"WolmutiVigilaBackup_{__version__}_", []

    def metti(sistema: str, nome: str, *pezzi: str, **altro) -> None:
        if not (cartella / (inizio + nome)).is_file():
            sys.exit(f"Manca {inizio}{nome}")
        testi = {x: " – ".join(TESTI[x].get(p, p) for p in pezzi) for x in LANGUAGES}
        file.append({"os": sistema, "nome": inizio + nome, **testi, **altro})

    for cpu in ("x64", "arm64"):
        metti("windows", f"Windows_{cpu}_setup.exe", "Windows 10/11", cpu, "installer")
        metti("windows", f"Windows_{cpu}_portable.zip", "Windows 10/11", cpu, "portatile")
    metti("macos", "macOS_universal.dmg", "macOS 13+", "Apple Silicon, Intel", ".dmg")
    metti("macos", "macOS_universal.zip", "macOS 13+", "Apple Silicon, Intel", ".zip")
    for cpu in ("x64", "arm64"):
        metti("linux", f"Linux_{cpu}.deb", "Ubuntu, Debian, Mint", cpu, ".deb")
        metti("linux", f"Linux_{cpu}.rpm", "Fedora, Rocky, AlmaLinux", cpu, ".rpm")
        metti("linux", f"Linux_{cpu}_portable.tar.gz", "Linux", cpu, "portatile")
    for x in LANGUAGES:
        metti("manuale", f"manual_{x}.pdf", TESTI[x]["manuale"], lingua=x)
    return {"nome": "Wolmuti Vigila Backup", "nome_en": "Wolmuti Vigila Backup", "versione": __version__,
            "data": datetime.date.today().isoformat(), "repo": REPO, "tag": f"v{__version__}",
            "pagina": f"{SITO}/it/{TESTI['it']['slug']}/", "youtube_it": "", "youtube_en": "", "demo": True,
            **{f"descrizione_{x}": TESTI[x]["descrizione"] for x in LANGUAGES}, "file": file}


def pagina(lang: str) -> str:
    x, e = TESTI[lang], html.escape
    base = f"https://github.com/{REPO}/blob/main"
    notizie = (QUI.parent / f"vigila/web/texts/news-{lang}.md").read_text(encoding="utf-8")
    notizie = re.sub(r"\[\[([a-z_.]+)\]\]", lambda m: t(lang, m[1]), notizie)
    novita = str(render(notizie)).replace("<h2>", '<p class="d">').replace("</h2>", "</p>")
    novita = novita.replace("<h3>", "<p><strong>").replace("</h3>", "</strong></p>")
    foto = "".join(
        f'<figure><a href="/demo/{NOME}/assets/schermata-{n}-{lang}.webp" target="_blank" rel="noopener">'
        f'<img src="/demo/{NOME}/assets/schermata-{n}-{lang}.webp" width="1600" height="1000" loading="lazy" alt="{e(testo)}"></a>'
        f"<figcaption>{e(testo)}</figcaption></figure>"
        for n, testo in zip(("inizio", "clienti", "dettaglio"), x["schermate"][1:], strict=True))
    legami = zip(x["sicurezza"], (f"sorgente/legal/{ {'it': 'CONDIZIONI-IT', 'en': 'CONDITIONS-EN', 'fr': 'CONDITIONS-FR', 'pt': 'CONDICOES-PT', 'es': 'CONDICIONES-ES'}[lang] }.txt",
                                  f"v{__version__}/SHA256.txt", f"v{__version__}/THIRD-PARTY.txt", "SECURITY.md"), strict=True)
    stile = (QUI / "pagina.css").read_text(encoding="utf-8").strip()
    corto = "it" if lang == "it" else "en"
    return f"""<!-- wp:group {{"align":"full","className":"wm-section","layout":{{"type":"constrained","contentSize":"1000px"}}}} -->
<div class="wp-block-group alignfull wm-section">
<!-- wp:html -->
<style>{stile}</style>
<div class="up-pagina"><dl class="up-fatti">{"".join(f"<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>" for a, b in x["fatti"])}</dl>
<div class="up-demo"><button type="button" aria-haspopup="dialog" data-demo="/demo/{NOME}/{lang}-index.html" data-titolo="{e(x["demo"][2])}" data-chiudi="{e(x["demo"][3])}"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M4 2l12 7-12 7z" fill="#5BB8FF"/></svg>{e(x["demo"][0])}</button><span>{e(x["demo"][1])}</span></div>
<div class="up-video"><svg viewBox="0 0 72 72" aria-hidden="true"><circle cx="36" cy="36" r="34" fill="none" stroke="#5BB8FF" stroke-width="3"/><path d="M29 23l22 13-22 13z" fill="#5BB8FF"/></svg><b>{e(x["video"][0])}</b><span>{e(x["video"][1])}</span></div>
<div class="up-nov"><h3>{e(x["novita"])}</h3>{novita}</div>
<div class="up-sch"><h3>{e(x["schermate"][0])}</h3><div class="g">{foto}</div></div>
[wolmuti_download app="vigila-backup" lang="{corto}"]
<div class="up-fine"><p>{" · ".join(f'<a href="{base}/{via}" target="_blank" rel="noopener">{e(nome)}</a>' for nome, via in legami)}</p><p>{e(x["marchi"])}</p></div></div>
<!-- /wp:html -->
</div>
<!-- /wp:group -->
"""


def main() -> None:
    cartella = Path(sys.argv[1]).resolve()
    demo(cartella / "demo")
    print("demo:", len(list((cartella / "demo").glob("*.html"))), "pagine")
    uscita = QUI / "pronti"
    uscita.mkdir(exist_ok=True)
    for lang in LANGUAGES:
        (uscita / f"pagina-{lang}.html").write_text(pagina(lang), encoding="utf-8")
    if "--solo-demo" not in sys.argv:
        (uscita / "voce.json").write_text(json.dumps({"vigila-backup": voce(cartella)}, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")


if __name__ == "__main__":
    main()
