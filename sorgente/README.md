# Wolmuti Vigila Backup (BETA)

Legge le caselle dove arrivano le mail dei backup dei clienti e avvisa se un backup è fallito, se ha bisogno di attenzione o se la mail non è arrivata. Python 3.12+, FastAPI, SQLite; si usa dal browser su http://localhost:8420, in italiano, inglese, francese, portoghese e spagnolo. L'uso è spiegato nel manuale: `vigila/web/texts/manual-*.md`, che è anche dentro il programma e in PDF.

## Struttura
- `vigila/` programma: `mail/` lettura IMAP e Microsoft 365, `parsers/` riconoscimento delle mail, `engine.py` controlli e avvisi, `notify/` canali, `web/` pagine. `i18n/` testi, `web/texts/` manuale e novità.
- `legal/` condizioni in cinque lingue; se cambiano: aumentare `TERMS_VERSION` in `vigila/wolmuti.py` e rifare il file unico con `python legal/unisci.py`.
- `pacchetti/` compilazione, installer e prove sui sistemi veri.
- `sito/` pagina, demo e voce per wolmuti.com.
- `docs/` manuali in PDF (`docs/manuale/genera.cjs`) e [controlli fatti](docs/CONTROLLI.md).
- `config.example.yaml` spiega ogni voce della configurazione scritta a mano.

## Comandi
```bash
pip install -e ".[dev]"
pytest && ruff check .
vigila --config config.yaml run        # poi http://localhost:8420
vigila test-mailbox | test-notify | check | parse report.eml
VIGILA=vigila node docs/manuale/genera.cjs
python pacchetti/terze_parti.py && python -m PyInstaller --noconfirm pacchetti/vigila.spec
python pacchetti/prova.py dist/vigila/vigila
```
Nelle prove si imposta `VIGILA_WOLMUTI_API=http://127.0.0.1:9`, così non si contatta mai wolmuti.com.

Il workflow «Pacchetti» prova il codice, compila per Windows e Linux (x64 e ARM64) e macOS (un solo file), prova installazione, aggiornamento e rimozione, cerca virus e raccoglie tutto nell'artifact `file`. «Controllo di sicurezza» gira anche ogni lunedì.

## Licenza
Il codice è pubblico per trasparenza e per compilare le versioni, ma non è open source: valgono le condizioni in `legal/`.
The source is public for transparency and to build the releases, but it is not open source: the terms in `legal/` apply.
