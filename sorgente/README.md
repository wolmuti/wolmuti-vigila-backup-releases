# Vigila Backup BETA · by wolmuti

**Italiano** · [English](#english)

Vigila Backup legge le caselle email dove arrivano i report dei backup dei clienti e ti avvisa quando:

1. **il backup è fallito** (rosso);
2. **la mail del backup non è arrivata** entro l'orario previsto (rosso);
3. **il backup richiede attenzione**, cioè è finito con avvisi (giallo).

Quando il problema si risolve ti manda un messaggio di "risolto". Ha una dashboard web in italiano e inglese.

## Cosa sa fare

- **Più caselle**: legge da quante caselle IMAP vuoi (Gmail, Microsoft 365, Aruba, Register, server propri...). Ogni mail viene letta una sola volta e non viene mai cancellata né spostata. Se la stessa mail arriva in due caselle, viene contata una volta sola.
- **Più mittenti per job**: ogni job può accettare report da più indirizzi, anche con `*` (es. `*@cliente.it`), e si può limitare a una casella precisa.
- **Software riconosciuti**: Veeam (B&R, Agent, M365), Acronis, Synology (Hyper Backup, Active Backup), Proxmox (vzdump), Duplicati, Windows Server Backup. Per tutti gli altri (script robocopy/rsync/restic/borg, Time Machine, Cobian, Macrium...) c'è un riconoscimento a parole chiave in italiano e inglese, a cui puoi aggiungere parole tue per ogni job.
- **Mail mancanti**: per ogni job dici quando deve arrivare la mail (ogni giorno, dal lunedì al venerdì, giorni scelti, oppure "almeno ogni N ore").
- **Notifiche**: email (SMTP), Telegram, Microsoft Teams (webhook dei Workflow). Promemoria se il problema resta, riepilogo giornaliero dei warning, "preso in carico" e "silenzia 24 ore" dalla dashboard.
- **Mail non riconosciute**: le mail che non corrispondono a nessun job finiscono in una pagina dedicata; se sono di errore ti avvisa lo stesso.

## Installazione

| Sistema | File |
|---|---|
| Windows 10 1809, 11, Server 2019 e successivi | `x64-setup.exe`, oppure `x64-portable.zip` |
| macOS 13 e successivi | `macOS-AppleSilicon.dmg` o `macOS-Intel.dmg` |
| Ubuntu 22.04, Debian 12 e successivi | `Linux_amd64.deb` |
| Fedora, Rocky e AlmaLinux 9 e successivi | `Linux_x86_64.rpm` |
| Altri Linux a 64 bit con glibc 2.34 | `Linux_portable.tar.gz` |

Poi si apre http://localhost:8420 e si configura tutto da lì. I passaggi, compresi gli avvisi di Windows e macOS per il programma non firmato, sono nel manuale in [docs](docs).

Dove sono i dati: `C:\ProgramData\Vigila Backup`, `~/Library/Application Support/Vigila Backup`, `/var/lib/vigila-backup`. Il file `config.yaml` si può modificare anche a mano: [config.example.yaml](config.example.yaml) spiega ogni voce.

| Comando | A cosa serve |
|---|---|
| `vigila test-mailbox` | prova l'accesso a tutte le caselle |
| `vigila test-notify` | manda una notifica di prova su tutti i canali |
| `vigila check` | legge le caselle una volta e stampa lo stato |
| `vigila parse report.eml` | mostra cosa capisce Vigila Backup da una mail salvata |

### Note sulle caselle

- **Gmail / Google Workspace**: attiva IMAP e usa una *password per le app*.
- **Microsoft 365**: l'accesso IMAP con sola password è disattivato da Microsoft. Serve l'accesso OAuth2/Microsoft Graph, previsto nella prossima versione.

## Sviluppo

```bash
pip install -e ".[dev]"
pytest
vigila --config config.yaml run
```

Il workflow [Pacchetti](.github/workflows/pacchetti.yml) prova il codice, compila per i tre sistemi e prova installazione e rimozione di ogni pacchetto. Regole, comandi e limiti noti: [CLAUDE.md](CLAUDE.md). Novità: [NOVITA.md](NOVITA.md). Vulnerabilità: [SECURITY.md](SECURITY.md).

Struttura: `vigila/` programma, `pacchetti/` compilazione e installer, `legal/` condizioni, `docs/` manuali, `tests/` prove.

---

## English

Vigila Backup reads the mailboxes where your customers' backup reports arrive and alerts you when a backup **failed**, when the **report mail did not arrive** in time, or when a backup **needs attention** (finished with warnings). It also tells you when things are back to normal. Web dashboard in Italian and English.

- **Multiple mailboxes** (any IMAP server); mail is only read, never deleted or moved; duplicates across mailboxes are counted once.
- **Multiple senders per job**, wildcards allowed, optionally restricted to one mailbox.
- **Built-in parsers**: Veeam, Acronis, Synology, Proxmox, Duplicati, Windows Server Backup, plus Italian/English keyword detection for anything else, with per-job custom words.
- **Missing-mail detection** with per-job schedules (daily, weekdays, chosen days, or "every N hours").
- **Alerts** via email, Telegram and Microsoft Teams, with reminders, a daily warning digest, acknowledge and 24-hour mute.

### Install

Use the installer for your system (`.exe`, `.dmg`, `.deb`, `.rpm`) or the portable version, then open http://localhost:8420 and set everything up from there. The user guide is in [docs](docs). The program is a free beta and is not digitally signed yet.

Microsoft 365 mailboxes need OAuth2 (planned); Gmail works with an app password.

Free wolmuti license: [legal/LICENZA-LICENSE.txt](legal/LICENZA-LICENSE.txt). Support: support@wolmuti.com
