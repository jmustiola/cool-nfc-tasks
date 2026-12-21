#!/usr/bin/env python3
"""Plantilla mínima para un módulo NFC en Python (ejecutor: termux).

Puedes adaptarla a tu ejecutor o eliminarla si tu módulo usa Bash, Go u otro flujo.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from urllib.parse import urlparse

ALLOWED_HOSTS = {"ejemplo.dev"}
PATH_RE = re.compile(r"^/[a-zA-Z0-9/_-]{0,64}$")


def read_tag_with_termux() -> dict:
    res = subprocess.run(
        ["termux-nfc", "-r", "full"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(
            res.stderr.strip() or f"termux-nfc salió con código {res.returncode}"
        )

    try:
        data = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Salida JSON inválida de termux-nfc: {exc}") from exc

    if not isinstance(data, dict):
        raise ValueError("Formato inesperado de respuesta.")
    if "error" in data:
        raise RuntimeError(str(data.get("description") or data["error"]))
    return data


def validate_uri(raw_uri: str) -> str:
    if not raw_uri or len(raw_uri) > 256:
        raise ValueError("URI vacía o demasiado larga.")

    parsed = urlparse(raw_uri)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in ALLOWED_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port is not None
    ):
        raise ValueError(f"Destino no permitido: {raw_uri}")
    if not PATH_RE.match(parsed.path or "/"):
        raise ValueError("Ruta fuera del patrón permitido.")
    return raw_uri


def main() -> int:
    try:
        tag = read_tag_with_termux()
        record = tag.get("record") or {}
        # Con termux-nfc conviene validar el campo URI reconstruido.
        uri = validate_uri(str(record.get("URI") or ""))
    except (subprocess.TimeoutExpired, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Tag válido detectado: {tag.get('id', 'sin-id')} -> {uri}")
    # TODO: reemplaza esta línea con la lógica real del módulo.
    return 0


if __name__ == "__main__":
    sys.exit(main())
