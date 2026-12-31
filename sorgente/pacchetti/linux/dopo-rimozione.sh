#!/bin/sh
# Configurazione e storico restano: si cancellano solo con "apt purge" oppure a mano.
if [ "$1" = "purge" ]; then
  rm -rf /var/lib/vigila-backup
  userdel vigila-backup >/dev/null 2>&1 || true
fi
[ -d /run/systemd/system ] && systemctl daemon-reload >/dev/null 2>&1
exit 0
