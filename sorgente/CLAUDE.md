# Vigila Backup

Programma BETA by wolmuti che legge le mail dei backup e avvisa se falliscono o non arrivano. Python 3.11+, FastAPI, SQLite.

## Regole
- Valgono le Policy Wolmuti: italiano e inglese insieme, parole semplici, «BETA · by wolmuti» nel titolo, dati solo sul computer dell'utente, niente inviato prima dell'accettazione delle condizioni.
- Ogni testo visibile sta in `vigila/i18n/it.json` e `en.json` con le stesse chiavi (c'è un test).
- La casella si legge soltanto: mai cancellare, spostare o segnare come lette le mail.
- Se cambiano i dati inviati o i rischi si aggiornano `legal/` (tre file: IT, EN e quello unico) e si aumenta `TERMS_VERSION` in `vigila/wolmuti.py`.
- Nelle prove non si contatta mai wolmuti.com: si usa la variabile `VIGILA_WOLMUTI_API`.
- Commit e documentazione in italiano. Mai password, token o mail vere nel repository.

## Comandi
- `pip install -e ".[dev]"` e `pytest`
- `vigila --config config.yaml run`, poi http://localhost:8420
- Pacchetti: workflow `Pacchetti`. In locale: `python pacchetti/terze_parti.py`, `python -m PyInstaller --noconfirm pacchetti/vigila.spec`, `python pacchetti/prova.py dist/vigila/vigila`
- Manuali: `VIGILA=vigila node docs/manuale/genera.cjs`

## Nuova versione
Aggiorna `vigila/__init__.py` (formato `X.Y.Z-beta.N`) e `NOVITA.md`, rigenera i manuali, poi tag `v<versione>`: crea una bozza di release.

## Limiti noti
- Microsoft 365 richiede OAuth2, non ancora supportato.
- Il riconoscimento delle mail è provato su esempi, non su mail vere dei programmi di backup.
- Programma non firmato per Windows e macOS.
- Mac Intel: `cryptography` resta alla 48 (nessun pacchetto pronto dalla 49 in poi); vedi `pyproject.toml`.
- `vigila-backup` va registrato nel modulo «Software wolmuti» del sito, altrimenti statistiche, segnalazioni e controllo versioni non arrivano.
