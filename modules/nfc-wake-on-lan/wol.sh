#!/bin/env bash

# extrae los argumentos del script, injectados en webhook
SERVICE="${1:-}"
SERVICE="${SERVICE#wol:}"

# configura la ubicacion de los perfiles
CONF="${HOME}/.nfc-wake-on-lan/hosts.conf"

if [[ -z "$SERVICE" ]]; then
    echo "Error: falta el nombre del servicio" >&2
    exit 1
fi

LINE=$(grep -E "^${SERVICE}\|" "$CONF" | head -n1 || true)

if [[ -z "$LINE" ]]; then
    echo "Error: equipo $SERVICE no encontrado en hosts.conf" >&2
    exit 1
fi

IFS="|" read -r _ MAC BROADCAST <<<"$LINE"

WOL_CURRENT_COMMAND=""
WOL_REQUIRED_COMMAND=(wol wakeonlan)

for cmd in "${WOL_REQUIRED_COMMAND[@]}"; do
    if command -v "$cmd" >/dev/null 2>&1; then
        WOL_CURRENT_COMMAND="$cmd"
        break
    fi
done

if [[ -z "$WOL_CURRENT_COMMAND" ]]; then
    echo "Error: no existe un comando para disparar Wake On LAN magic packets."
    exit 1
fi

echo "Ejecutando '$WOL_CURRENT_COMMAND'..."
sleep 1

# using wakeonlan command args as default
ARGS="-i $BROADCAST -p 9 $MAC"


[ "$WOL_CURRENT_COMMAND" == "wol" ] && ARGS="-h $BROADCAST -p 9 $MAC"

eval "$WOL_CURRENT_COMMAND" "$ARGS"

echo "Magic packet enviado a ${SERVICE} (${MAC} -> ${BROADCAST}:9)"