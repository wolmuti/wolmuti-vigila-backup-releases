# Wolmuti Vigila Backup

Legge le mail dei backup e avvisa se falliscono o non arrivano. Python, FastAPI, SQLite. Codice e comandi: `sorgente/README.md`.

- Valgono le policy Wolmuti, che si modificano solo nel progetto POLICY WOLMUTI. Pubblicare, cancellare o cambiare il sito solo dopo il sì di Alex.
- Ogni testo visibile sta in `sorgente/vigila/i18n/` in it, en, fr, pt (Portogallo), es, mai nel codice. Anche manuale, novità, condizioni, installer e pagina del sito sono in cinque lingue: `pytest` blocca ciò che manca. In francese si dà del voi, in portoghese del lei, in italiano e spagnolo del tu.
- Il nome è «Wolmuti Vigila Backup», sempre con BETA. I nomi interni restano quelli di prima (pacchetto Python `vigila`, `vigila-backup`, cartelle «Vigila Backup», attività di Windows, `com.wolmuti.vigilabackup`, AppId): cambiarli farebbe perdere dati e aggiornamenti.
- La casella si legge soltanto: mai cancellare, spostare o segnare come lette le mail.
- Se cambiano i dati inviati o i rischi si aggiornano le condizioni e si aumenta `TERMS_VERSION`.
- Se cambia il formato dell'archivio si aumenta `SCHEMA_VERSION` in `db.py`: prima il programma ne fa una copia.
- Password: formato Fernet, scritto con pycryptodome perché `cryptography` non ha più un pacchetto per i Mac Intel. Le password già salvate devono restare leggibili (c'è una prova).
- Nelle prove non si contatta mai wolmuti.com: `VIGILA_WOLMUTI_API=http://127.0.0.1:9`.
- La cartella `v<versione>/` di una versione pubblicata non si modifica mai: si fa una versione nuova.
- Il repository è pubblico: mai chiavi, password, mail vere o dati di persone. Commit e documentazione in italiano.

## Nuova versione
`vigila/__init__.py`, novità in `vigila/web/texts/news-*.md`, manuali PDF, `docs/CONTROLLI.md`; superato il workflow «Pacchetti», il workflow «Versione» (con il numero di quell'esecuzione) mette i file in `v<versione>/`; poi `python sito/prepara.py ../v<versione>` e `node sito/schermate.cjs ../v<versione>/demo` preparano demo, pagine e voce per il sito (`sito/pronti/`).

## Limiti noti
- Microsoft 365 (`mail/microsoft.py`, Microsoft Graph con il solo permesso `Mail.Read`) è provato con un server di prova, non con un'organizzazione vera. `CLIENT_ID` è vuoto finché Alex non registra l'applicazione: fino ad allora ogni casella chiede il suo.
- Il riconoscimento è provato su esempi, non su mail vere dei programmi di backup.
- Programma non firmato per Windows e macOS.
