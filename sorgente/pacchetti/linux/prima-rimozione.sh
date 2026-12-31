#!/bin/sh
# deb: "remove"; rpm: 0. In un aggiornamento ("upgrade" o 1) il servizio viene riavviato dalla nuova versione.
if [ "$1" = "remove" ] || [ "$1" = "0" ]; then
  if [ -d /run/systemd/system ]; then
    systemctl disable --now vigila-backup.service >/dev/null 2>&1 || true
  fi
fi
exit 0
