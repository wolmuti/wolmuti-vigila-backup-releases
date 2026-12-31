Wolmuti Vigila Backup legge la casella dove arrivano le mail dei backup dei tuoi clienti e ti avvisa se un backup è fallito, se ha bisogno di attenzione o se la mail non è arrivata. Funziona su Windows, macOS e Linux, in cinque lingue.
> Questa è una versione **BETA gratuita**: può contenere errori. Non affidarti solo a Wolmuti Vigila Backup: continua a controllare i backup nei programmi che li eseguono e prova ogni tanto a ripristinarli.
## 1. Installare
Scarica il programma solo da wolmuti.com: la pagina propone da sola il file giusto per il tuo computer. Accanto ai file trovi le impronte SHA-256, per controllare che lo scaricamento sia integro.
### Windows
Per Windows 10 (dalla versione 1809), Windows 11 e Windows Server 2019 o successivi. Usa il file `Windows_x64_setup.exe`, oppure `Windows_arm64_setup.exe` se il computer ha un processore ARM: se sbagli, l'installer te lo dice. Se compare «Windows ha protetto il PC» premi Ulteriori informazioni, poi Esegui comunque: il programma non è ancora firmato digitalmente. Dopo l'installazione parte da solo con il computer, anche se nessuno ha effettuato l'accesso.
### macOS
Per macOS 13 o successivo: un solo file, `macOS_universal.dmg`, per tutti i Mac. Aprilo, trascina il programma su Applicazioni e aprilo da lì. La prima volta macOS può bloccarlo: vai in Impostazioni di Sistema, Privacy e sicurezza, scorri in basso e premi **Apri comunque**. Da quel momento parte quando accedi al Mac.
### Linux
Per distribuzioni con systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky e AlmaLinux 9, o successive. I file `x64` sono per i processori Intel e AMD, `arm64` per quelli ARM.
- Ubuntu, Debian e Mint: `sudo apt install ./nome-del-file.deb`
- Fedora, Rocky e AlmaLinux: `sudo dnf install ./nome-del-file.rpm`
Il programma diventa un servizio con un suo utente, senza permessi da amministratore. Stato: `systemctl status vigila-backup`.
### Versione portatile
Per Windows e Linux. Estrai l'archivio in una cartella e avvia `vigila.exe` (su Linux `vigila`). Controlla i backup solo finché la finestra resta aperta e tiene i dati accanto al programma, nella cartella `Vigila Backup - dati`.
### Primo avvio
Si usa dal browser, all'indirizzo `http://localhost:8420`: lo apri anche dal menu Start, dalle Applicazioni o dall'elenco dei programmi. Leggi e accetta le condizioni. La lingua si cambia in basso a destra, il tema chiaro o scuro in **[[nav.settings]]**.
Vuoi vedere com'è prima di configurarlo? Premi **[[demo.start]]**: clienti e mail sono inventati e spariscono con **[[demo.stop]]**.
![Prima di cominciare](vuoto)
## 2. Collegare la casella
In **[[nav.settings]]** premi **[[settings.add_mailbox]]** e scrivi server, utente e password. Quando salvi, il programma prova subito l'accesso e ti dice se funziona. Puoi collegare quante caselle vuoi.
- **Gmail e Google Workspace**: server `imap.gmail.com`, con una password per le app.
- **Microsoft 365**: premi **[[settings.add_microsoft]]** e segui la parte qui sotto. La password si scrive solo sul sito di Microsoft.
- **Altri fornitori**: usa il server IMAP che ti indicano loro.
Il programma legge soltanto: non cancella, non sposta e non segna le mail come lette. La prima volta legge gli ultimi 7 giorni.
Se per mezz'ora una casella non si riesce a leggere, ricevi un avviso: senza mail nessuno può sapere come vanno i backup.
### Microsoft 365
Scrivi un nome e, se le mail arrivano in una casella condivisa, il suo indirizzo. Dopo **[[form.save]]** premi **[[microsoft.go]]** e accedi con l'account che può leggere la casella. Il programma chiede solo il permesso di leggere la posta (`Mail.Read`, o `Mail.Read.Shared` per le caselle condivise): non può cancellare, spostare o inviare nulla.
Di solito Microsoft 365 chiede il consenso di un amministratore, una volta sola per organizzazione. L'accesso si rinnova da solo; se il programma resta spento per 90 giorni, se cambi la password o se qualcuno lo toglie, ricevi un avviso e lo ripeti.
Se il programma chiede l'**[[microsoft.client_id]]**, un amministratore registra l'applicazione in Microsoft Entra (`entra.microsoft.com`):
- In Registrazioni app crea una nuova registrazione, per una sola organizzazione o per più organizzazioni.
- Come piattaforma scegli «Applicazioni per dispositivi mobili e desktop», non Web, con l'indirizzo di ritorno `http://localhost/microsoft/return`.
- In Autorizzazioni API aggiungi le autorizzazioni delegate di Microsoft Graph `Mail.Read`, `offline_access`, `openid` e `profile`, più `Mail.Read.Shared` per le caselle condivise. Poi concedi il consenso amministratore.
- Copia nel programma l'ID applicazione. Se l'hai registrata per una sola organizzazione, scrivi anche il suo dominio. Non serve nessun segreto client.
![Collegare una casella](casella)
## 3. Scegliere i backup da controllare
Ogni backup da controllare è un **job**. Il modo più rapido è partire da una mail già arrivata: in **[[unmatched.title]]** premi **[[unmatched.create]]** e trovi già compilati mittente, oggetto e programma. Controlla che l'oggetto non contenga parti che cambiano ogni giorno, come date o numeri.
- **[[jobform.match]]**: mittente, testo dell'oggetto o testo della mail. Se compili più campi devono valere tutti. Con `*@cliente.it` accetti tutti gli indirizzi di quel dominio.
- **[[jobform.when]]**: ogni giorno, dal lunedì al venerdì, nei giorni che scegli, oppure almeno una ogni tot ore. Se entro l'orario più la tolleranza la mail non c'è, parte l'avviso.
- **[[jobform.words]]**: servono solo se il programma non capisce da solo se un backup è riuscito.
![Un nuovo job](job)
### Programmi riconosciuti
Veeam, Acronis, Synology, Proxmox, Duplicati e Windows Server Backup. Per tutti gli altri, compresi gli script, il programma cerca nella mail parole come «fallito», «errore» o «completato», in cinque lingue.
## 4. Ricevere gli avvisi
In **[[nav.settings]]** scegli dove riceverli: **email**, **Telegram** o **Microsoft Teams**, anche insieme. Per ogni canale decidi quali avvisi mandare. Poi premi **[[settings.test]]**.
In **[[general.title]]** decidi ogni quanto ripetere l'avviso se il problema resta e a che ora ricevere il riepilogo dei backup da controllare.
> Attiva **Rapporto giornaliero**: è un messaggio che arriva ogni giorno anche se va tutto bene. Se un giorno manca, il computer che controlla i backup è spento, senza rete o fermo, e non può avvisarti in altro modo.
## 5. Usarlo ogni giorno
![La pagina iniziale](oggi)
La pagina **[[nav.today]]** mette in alto ciò che ha bisogno di te: rosso per i backup falliti e le mail mancanti, arancione per quelli da controllare, verde per quelli riusciti. Accanto al colore c'è sempre la parola.
![Il dettaglio di un backup](dettaglio)
Apri un backup per leggere la mail originale e lo storico. Con **[[job.ack]]** fermi i promemoria di quel problema; con **[[job.mute]]** fermi tutti i suoi avvisi per un giorno.
![I clienti](clienti)
In **[[nav.clients]]** trovi tutti i job con gli ultimi 14 esiti e un campo per cercare. In **[[nav.log]]** vedi tutti gli avvisi e quelli che non è stato possibile inviare.
## 6. Dati e sicurezza
Mail, storico, configurazione e password restano sul tuo computer. Le password sono cifrate, ma la chiave è sullo stesso computer, perché il programma deve leggere la posta da solo: proteggi il computer e le sue copie di sicurezza. L'archivio delle mail non è cifrato.
Dove sono i dati:
- **Windows**: `C:\ProgramData\Vigila Backup`, accessibile solo agli amministratori
- **macOS**: `Libreria/Application Support/Vigila Backup`, nella tua cartella Inizio
- **Linux**: `/var/lib/vigila-backup`
Per salvare tutto, ferma il programma e copia l'intera cartella: servono sia `config.yaml` sia `vigila.key`. Per portare i dati in un altro programma premi **[[export.button]]** in **[[nav.settings]]**.
### Aprirlo da altri computer
All'inizio la pagina si apre solo dal computer dove è installato, e chiunque usi quel computer può aprirla. Per aggiungere una password, o per raggiungerla dalla rete, modifica la parte `web` del file `config.yaml` e riavvia il programma: con `host: 0.0.0.0` nome utente e password sono obbligatori. Il collegamento non è cifrato: usalo solo in una rete fidata o attraverso una VPN.
## 7. Aggiornare, fermare e disinstallare
**Aggiornare**: scarica la nuova versione da wolmuti.com e installala sopra la vecchia. Configurazione e storico restano, e prima di cambiare il formato dell'archivio il programma ne fa una copia. Su Windows, se la nuova versione non parte, l'installer rimette quella di prima. Il programma controlla una volta al giorno se c'è una versione nuova, ma non si aggiorna da solo.
Su Mac, se avevi la 0.2.0, dopo l'aggiornamento sposta nel Cestino la vecchia app `Vigila Backup`: ora si chiama `Wolmuti Vigila Backup`.
**Disinstallare**:
- **Windows**: Impostazioni, App, Wolmuti Vigila Backup, Disinstalla. Ti chiede se eliminare anche i dati.
- **macOS**: in **[[nav.settings]]** premi **[[settings.quit]]**, poi trascina l'app nel Cestino. Per eliminare anche i dati, cancella la cartella indicata sopra.
- **Linux**: `sudo apt remove vigila-backup` conserva i dati, `sudo apt purge vigila-backup` li elimina. Su Fedora e simili `sudo dnf remove vigila-backup` li conserva: per eliminarli cancella la cartella indicata sopra.
## 8. Che cosa non è ancora stato provato
- Le mail vere dei singoli programmi di backup: il riconoscimento è stato provato su esempi. Controlla i primi esiti a mano.
- Le caselle Microsoft 365 di organizzazioni vere: la lettura è stata provata con un server di prova che risponde come quello di Microsoft.
- L'installazione su computer diversi da quelli usati per le prove automatiche.
- Un uso prolungato con molte caselle e molti clienti.
## 9. Assistenza
In **[[nav.support]]** puoi scrivere a wolmuti direttamente dal programma. Con **[[support.preview]]** leggi tutto ciò che parte prima di inviarlo. Il registro degli errori parte solo se lo scegli. Oppure scrivi a **support@wolmuti.com**.
© 2026 Fly System di Toto Alex – wolmuti. [[support.marks]]
