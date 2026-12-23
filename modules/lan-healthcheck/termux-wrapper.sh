#!/data/data/com.termux/files/usr/bin/sh
set -eu
PROFILES="${LAN_HEALTH_PROFILES:-$HOME/storage/shared/nfc-health/profiles}"
exec python3 "$HOME/.termux/tasker/check.py" "$1" "$PROFILES"
