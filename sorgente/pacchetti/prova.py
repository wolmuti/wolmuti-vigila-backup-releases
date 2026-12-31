"""Prova il programma compilato, dal primo avvio al salvataggio di una casella.

Uso: python pacchetti/prova.py PERCORSO/vigila [--rete]
Con --rete prova anche il collegamento protetto a un server IMAP vero (accesso rifiutato, certificato valido).
Le chiamate a wolmuti.com sono dirottate: la prova non entra nelle statistiche.
"""
import http.cookiejar
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

URL = "http://localhost:8420"


def main() -> None:
    exe, network = Path(sys.argv[1]).resolve(), "--rete" in sys.argv
    folder = Path(tempfile.mkdtemp())
    web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()),
                                      urllib.request.ProxyHandler({}))
    web.addheaders = [("Accept-Language", "it-IT")]

    def page(path: str, **form) -> str:
        data = urllib.parse.urlencode(form).encode() if form else None
        with web.open(URL + path, data, timeout=90) as r:
            return r.read().decode()

    def expect(text: str, where: str) -> None:
        if text not in where:
            sys.exit(f"MANCA «{text}» in:\n{where[:3000]}")
        print("ok:", text)

    env = {**os.environ, "VIGILA_WOLMUTI_API": "http://127.0.0.1:9"}
    eml = Path(__file__).resolve().parent.parent / "tests" / "samples" / "veeam_failed.eml"
    out = subprocess.run([exe, "parse", eml], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode:
        sys.exit(f"Il programma non parte (codice {out.returncode}):\n{out.stderr[-3000:]}")
    expect("failed", out.stdout)
    process = subprocess.Popen([exe, "--config", folder / "config.yaml", "run"], env=env)
    try:
        for _ in range(80):
            try:
                health = json.loads(page("/health"))
                break
            except OSError:
                time.sleep(0.5)
        else:
            sys.exit("Il programma non risponde")
        print(health)
        expect("LICENZA D&#39;USO", page("/"))
        expect("Per cominciare", page("/welcome", accept="1", clauses="1", timezone="Europe/Rome"))
        expect("Studio Legale Aurora", page("/demo", on="1"))
        page("/demo", on="")
        expect("END USER LICENSE", page("/lang?code=en&next=/license"))
        expect("OpenSSL", page("/license"))
        expect("Montserrat", page("/license"))
        for code, words in (("fr", "CONTRAT|LICENCE D"), ("pt", "LICENÇA DE"), ("es", "LICENCIA DE")):
            expect(words.split("|")[-1], page(f"/lang?code={code}&next=/license"))
        expect("Wolmuti Vigila Backup BETA</title>", page("/lang?code=it&next=/guide/manual"))
        host = "imap.gmail.com" if network else "127.0.0.1"
        answer = page("/settings/mailbox/new", host=host, port="993", ssl="1", username="prova@example.com",
                      password="segreta-di-prova", folders="INBOX", name="Prova")
        expect("Casella Prova salvata, ma", answer)
        if network:
            expect("Invalid credentials", answer)  # quindi il certificato è stato verificato
        saved = (folder / "config.yaml").read_text(encoding="utf-8")
        expect("enc:", saved)
        if "segreta-di-prova" in saved + page("/settings"):
            sys.exit("Password in chiaro")
    finally:
        process.terminate()
        process.wait(15)
    print("Prova superata")


if __name__ == "__main__":
    main()
