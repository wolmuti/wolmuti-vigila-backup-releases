#!/bin/bash
# Prova su un Mac con l'app già copiata in Applicazioni: avvio, avvio automatico, aggiornamento, chiusura, dati.
set -euo pipefail
APP="/Applications/Wolmuti Vigila Backup.app"
DATI="$HOME/Library/Application Support/Vigila Backup"
attendi() { curl -sS --retry 40 --retry-delay 1 --retry-all-errors http://localhost:8420/health; echo; }

# come se prima ci fosse stata la 0.2.0: l'app aveva un altro nome, l'avvio automatico puntava lì
mkdir -p "$HOME/Library/LaunchAgents"
cat > "$HOME/Library/LaunchAgents/com.wolmuti.vigilabackup.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict><key>Label</key><string>com.wolmuti.vigilabackup</string><key>ProgramArguments</key>
<array><string>/Applications/Vigila Backup.app/Contents/MacOS/vigila</string><string>run</string></array></dict></plist>
P
open "$APP"
attendi
curl -sSL http://localhost:8420/ | grep "Wolmuti Vigila Backup BETA</title>"
launchctl print "gui/$(id -u)/com.wolmuti.vigilabackup" | grep "state = running"
grep -q "Wolmuti Vigila Backup.app" "$HOME/Library/LaunchAgents/com.wolmuti.vigilabackup.plist"
test "$(stat -f %Lp "$DATI")" = 700

# aggiornamento: si copia la nuova app sopra la vecchia, i dati restano
echo "# segno" >> "$DATI/config.yaml"
ditto "$APP" /tmp/nuova.app && rm -rf "$APP" && ditto /tmp/nuova.app "$APP"
open -W "$APP"   # aspetta che l'icona abbia finito: altrimenti riavvierebbe il programma mentre qui sotto si chiude
attendi
grep -q "# segno" "$DATI/config.yaml"

# rifiutare le condizioni chiude il programma, e launchd non lo riavvia
curl -sS -H "Accept-Language: it" -X POST http://localhost:8420/welcome/refuse | grep -m1 "Wolmuti Vigila Backup si è chiuso"
sleep 12
if curl -s http://localhost:8420/health; then echo "Ancora in funzione"; exit 1; fi
open "$APP"   # riaprirlo lo rimette in funzione
attendi
