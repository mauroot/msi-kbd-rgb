#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Ejecutar con sudo: sudo ./uninstall.sh"; exit 1; }
systemctl disable --now msi-kbd-rgb.service 2>/dev/null || true
rm -f /etc/systemd/system/msi-kbd-rgb.service /usr/lib/systemd/system-sleep/msi-kbd-rgb \
      /usr/local/bin/msi-kbd-rgb /etc/udev/hwdb.d/90-msi-crosshair17-kbd.hwdb
rm -rf /var/lib/msi-kbd-rgb
systemctl daemon-reload
systemd-hwdb update
udevadm trigger --subsystem-match=input --action=change
echo "Desinstalado."
