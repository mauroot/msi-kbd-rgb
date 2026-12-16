#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "Ejecutar con sudo: sudo ./install.sh"; exit 1; }
H="$(cd "$(dirname "$0")" && pwd)"
install -m 755 "$H/src/msi-kbd-rgb.py" /usr/local/bin/msi-kbd-rgb
install -m 644 "$H/system/90-msi-crosshair17-kbd.hwdb" /etc/udev/hwdb.d/
systemd-hwdb update
udevadm trigger --subsystem-match=input --action=change
install -m 755 "$H/system/msi-kbd-rgb.sleep" /usr/lib/systemd/system-sleep/msi-kbd-rgb
install -m 644 "$H/system/msi-kbd-rgb.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable msi-kbd-rgb.service
systemctl restart msi-kbd-rgb.service
sleep 1
systemctl --no-pager --lines=5 status msi-kbd-rgb.service
echo "Instalación completa."
