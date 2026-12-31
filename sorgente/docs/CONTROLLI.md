# Controlli fatti, con la data

## 0.4.0-beta.1 (in preparazione)
- Microsoft 365, documentazione Microsoft letta il 31/12/2026: `Mail.Read` delegato è il permesso minimo che dà il testo delle mail (`Mail.ReadBasic` non lo dà, `IMAP.AccessAsUser.All` permetterebbe anche di cancellare). Accesso con codice di autorizzazione e PKCE, senza segreti; il «device code» è escluso perché Microsoft consiglia di bloccarlo.
- Con le impostazioni consigliate da Microsoft questi permessi richiedono il consenso di un amministratore.

## 0.3.0-beta.1
Che cosa mancava rispetto alle policy Wolmuti nella 0.2.0-beta.1, ora corretto: nome senza «Wolmuti», due lingue invece di cinque, niente ARM per Windows e Linux, due file per Mac, nessuna demo sul sito, controlli di sicurezza non ripetuti da soli.

- 31/12/2026, prove automatiche: 71 superate, `ruff` senza segnalazioni.
- 31/12/2026, nome: ricerca in internet di «Wolmuti Vigila Backup», nessun altro programma con questo nome. Le banche dati ufficiali dei marchi (UIBM, EUIPO) non sono state consultate.
- 31/12/2026, password e chiavi dimenticate: gitleaks sui file e su tutta la storia del vecchio repository, nessuna trovata.
- 31/12/2026, codice e componenti: `bandit` senza problemi medi o gravi; `pip-audit` nel workflow «Sicurezza», che si ripete ogni settimana.
- 31/12/2026, contrasto: bianco su #1C74BD 4,9 a 1, testo secondario sul fondo 6,3 a 1.
- 31/12/2026, finestra a 1280 e a 390 punti, tema chiaro e scuro: nessuno scorrimento laterale, nessun errore del browser.
- 31/12/2026, demo: 181 pagine in cinque lingue, nessun legame rotto, funziona con le regole di sicurezza del sito e non invia nulla.
- 31/12/2026, installazione, aggiornamento dalla 0.2.0-beta.1, primo avvio e disinstallazione: superati nell'esecuzione 52929238581 del workflow «Pacchetti» su Windows (x64 e ARM), macOS (Apple Silicon e Intel), Ubuntu, Fedora e AlmaLinux (x64 e ARM). Si ripetono a ogni modifica.
- 31/12/2026, virus: ClamAV su tutti i file della versione, nessuno trovato.
- 31/12/2026, dati personali: l'informativa di wolmuti.com descrive già tutto ciò che il programma invia (installazione, uso giornaliero facoltativo, segnalazioni).

## Eccezioni e limiti
- Programma non ancora firmato per Windows e macOS: lo dicono la pagina e il manuale. Arriva con la versione ufficiale.
- Nessun video: nel programma e nella pagina c'è lo spazio «Video in arrivo».
- Il riconoscimento delle mail è provato su esempi, non su mail vere dei programmi di backup.
- Microsoft 365: provato con un server di prova, non ancora con un'organizzazione vera.
