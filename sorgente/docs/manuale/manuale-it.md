Vigila Backup legge la casella dove arrivano le mail dei backup dei tuoi clienti e ti avvisa se un backup è fallito, se ha bisogno di attenzione o se la mail non è arrivata. Funziona su Windows, macOS e Linux, in italiano e in inglese.
> Questa è una versione **BETA gratuita**: può contenere errori. Non affidarti solo a Vigila Backup: continua a controllare i backup nei programmi che li eseguono e prova ogni tanto a ripristinarli.
## 1. Installare
### Windows
Per Windows 10 (dalla versione 1809), Windows 11 e Windows Server 2019 o successivi, a 64 bit. Apri il file `x64-setup.exe`. Se compare «Windows ha protetto il PC» premi Ulteriori informazioni, poi Esegui comunque: il programma non è ancora firmato digitalmente. Vigila Backup parte da solo con il computer, anche se nessuno ha effettuato l'accesso.
### macOS
Per macOS 13 o successivo. Scegli il file giusto: `AppleSilicon` per i Mac con chip M1 e successivi, `Intel` per gli altri. Apri il `.dmg`, trascina Vigila Backup su Applicazioni e aprilo da lì. La prima volta macOS può bloccarlo: vai in Impostazioni di Sistema, Privacy e sicurezza, scorri in basso e premi **Apri comunque**. Da quel momento parte quando accedi al Mac.
### Linux
Per distribuzioni a 64 bit con systemd: Ubuntu 22.04, Debian 12, Fedora, Rocky e AlmaLinux 9, o successive.
- Ubuntu, Debian e Mint: `sudo apt install ./nome-del-file.deb`
- Fedora, Rocky e AlmaLinux: `sudo dnf install ./nome-del-file.rpm`
Vigila Backup diventa un servizio con un suo utente, senza permessi da amministratore. Stato e registro: `systemctl status vigila-backup`.
### Versione portatile
Estrai l'archivio in una cartella e avvia `vigila.exe` (su Linux `vigila`). Controlla i backup solo finché la finestra resta aperta e tiene i dati accanto al programma, nella cartella `Vigila Backup - dati`.
### Primo avvio
Vigila Backup si usa dal browser, all'indirizzo `http://localhost:8420`: lo apri anche dal menu Start, dalle Applicazioni o dall'icona sul desktop. Leggi e accetta le condizioni. La lingua si cambia con IT ed EN in alto a destra.
Vuoi vedere com'è prima di configurarlo? Premi **Guarda prima un esempio**: clienti e mail sono inventati e spariscono con **Torna ai tuoi dati**.
![Prima di cominciare](vuoto)
## 2. Collegare la casella
In **Impostazioni** premi **Aggiungi casella** e scrivi server, utente e password. Quando salvi, il programma prova subito l'accesso e ti dice se funziona. Puoi collegare quante caselle vuoi.
- **Gmail e Google Workspace**: server `imap.gmail.com`, con una password per le app.
- **Microsoft 365**: non è ancora supportato, perché Microsoft non accetta più l'accesso con la sola password. Per ora inoltra le mail dei backup a una casella di un altro fornitore.
- **Aruba, Register e altri**: usa il server IMAP indicato dal fornitore.
Vigila Backup legge soltanto: non cancella, non sposta e non segna le mail come lette. La prima volta legge gli ultimi 7 giorni.
![Collegare una casella](casella)
## 3. Scegliere i backup da controllare
Ogni backup da controllare è un **job**. Il modo più rapido è partire da una mail già arrivata: in **Mail non riconosciute** premi **Crea un job da questa mail** e trovi già compilati mittente, oggetto e programma. Controlla che l'oggetto non contenga parti che cambiano ogni giorno, come date o numeri.
- **Come riconoscere la mail**: mittente, testo dell'oggetto o testo della mail. Se compili più campi devono valere tutti. Con `*@cliente.it` accetti tutti gli indirizzi di quel dominio.
- **Quando deve arrivare**: ogni giorno, dal lunedì al venerdì, nei giorni che scegli, oppure almeno una ogni tot ore. Se entro l'orario più la tolleranza la mail non c'è, parte l'avviso.
- **Parole che decidono l'esito**: servono solo se il programma non capisce da solo se un backup è riuscito.
![Un nuovo job](job)
### Programmi riconosciuti
Veeam, Acronis, Synology, Proxmox, Duplicati e Windows Server Backup. Per tutti gli altri, compresi gli script, il programma cerca nella mail parole italiane e inglesi come «fallito», «errore», «completed».
## 4. Ricevere gli avvisi
In **Impostazioni** scegli dove riceverli: **email**, **Telegram** o **Microsoft Teams**, anche insieme. Per ogni canale decidi quali avvisi mandare. Poi premi **Invia notifica di prova**.
In **Generali** decidi ogni quanto ripetere l'avviso se il problema resta e a che ora ricevere il riepilogo dei backup da controllare.
> Prova ogni tanto gli avvisi. Se il computer con Vigila Backup è spento o senza rete non può avvisarti.
## 5. Usarlo ogni giorno
![La pagina Oggi](oggi)
La pagina **Oggi** mette in alto ciò che ha bisogno di te: rosso per i backup falliti e le mail mancanti, giallo per quelli da controllare.
![Il dettaglio di un backup](dettaglio)
Apri un backup per leggere la mail originale e lo storico. Con **Preso in carico** fermi i promemoria di quel problema; con **Silenzia 24 ore** fermi tutti i suoi avvisi per un giorno.
![I clienti](clienti)
In **Clienti** trovi tutti i job con gli ultimi 14 esiti: verde riuscito, giallo da controllare, rosso fallito.
## 6. Dati e sicurezza
Mail, storico, configurazione e password restano sul tuo computer. Le password sono cifrate, ma la chiave è sullo stesso computer, perché il programma deve leggere la posta da solo: proteggi il computer e le sue copie di sicurezza. L'archivio delle mail non è cifrato.
Dove sono i dati:
- **Windows**: `C:\ProgramData\Vigila Backup`, accessibile solo agli amministratori
- **macOS**: `Libreria/Application Support/Vigila Backup`, nella tua cartella Inizio
- **Linux**: `/var/lib/vigila-backup`
Per salvare tutto, ferma il programma e copia l'intera cartella: servono sia `config.yaml` sia `vigila.key`.
### Aprirlo da altri computer
All'inizio la pagina si apre solo dal computer dove è installato, e chiunque usi quel computer può aprirla. Per aggiungere una password, o per raggiungerla dalla rete, modifica la parte `web` del file `config.yaml` e riavvia il programma: con `host: 0.0.0.0` nome utente e password sono obbligatori. Il collegamento non è cifrato: usalo solo in una rete fidata o attraverso una VPN.
## 7. Aggiornare, fermare e disinstallare
**Aggiornare**: scarica la nuova versione da wolmuti.com e installala sopra la vecchia. Configurazione e storico restano. Il programma controlla una volta al giorno se c'è una versione nuova, ma non si aggiorna da solo.
**Disinstallare**:
- **Windows**: Impostazioni, App, Vigila Backup, Disinstalla. Ti chiede se eliminare anche i dati.
- **macOS**: in Impostazioni di Vigila Backup premi **Ferma Vigila Backup**, poi trascina l'app nel Cestino.
- **Linux**: `sudo apt remove vigila-backup` conserva i dati, `sudo apt purge vigila-backup` li elimina. Su Fedora e simili `sudo dnf remove vigila-backup` li conserva.
## 8. Che cosa non è ancora stato provato
- Le mail vere dei singoli programmi di backup: il riconoscimento è stato provato su esempi. Controlla i primi esiti a mano.
- L'installazione su computer diversi da quelli usati per le prove automatiche.
- Un uso prolungato con molte caselle e molti clienti.
## 9. Assistenza
In **Assistenza** puoi scrivere a wolmuti direttamente dal programma. Il registro degli errori parte solo se lo scegli e puoi leggerlo prima. Oppure scrivi a **support@wolmuti.com**.
