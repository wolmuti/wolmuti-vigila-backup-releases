#!/bin/sh
set -e
if ! getent passwd vigila-backup >/dev/null; then
  useradd --system --user-group --home-dir /var/lib/vigila-backup --no-create-home --shell /usr/sbin/nologin vigila-backup
fi
if [ -d /run/systemd/system ]; then
  systemctl daemon-reload
  systemctl enable vigila-backup.service >/dev/null 2>&1 || true
  systemctl restart vigila-backup.service || true
fi
echo "Vigila Backup BETA by wolmuti: http://localhost:8420"
