#!/usr/bin/env python3
"""Inspecciona un tag NFC en modo solo lectura usando termux-nfc (o --stdin)."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys

MAX_INPUT_BYTES = 16 * 1024
MAX_FIELD_LEN = 256
MAX_URI_LEN = 2048
MAX_TECH_ITEMS = 16

HEX_ID_RE = re.compile(r"^[0-9a-fA-F]{2,32}$")
CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")

TNF_LABELS = {
    0: "Empty",
    1: "Well-Known (NFC Forum)",
    2: "Media-type (MIME)",
    3: "Absolute URI",
    4: "External Type",
    5: "Unknown",
    6: "Unchanged",
    7: "Reserved",
}


def sanitize_text(value: object, max_len: int = MAX_FIELD_LEN) -> str:
    """Elimina caracteres de control (incluidos escapes ANSI) y trunca la salida."""
    if value is None:
        return ""
    text = CTRL_CHARS_RE.sub("", str(value)).strip()
    if len(text) > max_len:
        return text[: max_len - 3] + "..."
    return text


def is_strict_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def format_uid(raw_id: object) -> str:
    uid = sanitize_text(raw_id, max_len=64)
    if not uid:
        return "no disponible"
    if HEX_ID_RE.match(uid) and len(uid) % 2 == 0:
        grouped = ":".join(uid[i : i + 2].upper() for i in range(0, len(uid), 2))
        return f"{grouped} ({len(uid) // 2} bytes)"
    return uid


def read_from_termux(timeout: int) -> str:
    try:
        res = subprocess.run(
            ["termux-nfc", "-r", "full"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise RuntimeError(
            "No se encontró 'termux-nfc'. Instala el paquete 'termux-api' y la app Termux:API."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            f"Tiempo de espera agotado ({timeout}s) esperando un tag NFC."
        ) from exc

    if res.returncode != 0:
        detail = sanitize_text(res.stderr) or f"código de salida {res.returncode}"
        raise RuntimeError(f"termux-nfc falló: {detail}")

    if len(res.stdout.encode("utf-8", errors="ignore")) > MAX_INPUT_BYTES:
        raise ValueError("La respuesta excede el tamaño máximo permitido.")
    return res.stdout


def read_from_stdin() -> str:
    raw = sys.stdin.read(MAX_INPUT_BYTES + 1)
    if len(raw.encode("utf-8", errors="ignore")) > MAX_INPUT_BYTES:
        raise ValueError("La entrada por stdin excede el tamaño máximo permitido.")
    return raw


def parse_tag_data(raw_json: str) -> dict:
    if not raw_json.strip():
        raise ValueError("No se recibió salida JSON.")

    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Salida JSON inválida: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ValueError("Se esperaba un objeto JSON en la raíz.")

    if "error" in data:
        err = sanitize_text(data.get("error"), 64) or "desconocido"
        desc = sanitize_text(data.get("description"), 160)
        suffix = f" ({desc})" if desc else ""
        raise RuntimeError(
            f"Error de lectura del tag: {err}{suffix}. Mantén el tag fijo y verifica que tenga formato NDEF."
        )

    raw_tech = data.get("techList")
    tech_list: list[str] = []
    if isinstance(raw_tech, list):
        tech_list = [
            sanitize_text(item, 80)
            for item in raw_tech[:MAX_TECH_ITEMS]
            if isinstance(item, str) and sanitize_text(item, 80)
        ]

    max_size = data.get("maxSize")
    max_size_val = max_size if is_strict_int(max_size) and max_size >= 0 else None

    raw_record = data.get("record")
    record_info: dict[str, object] | None = None
    if isinstance(raw_record, dict):
        raw_tnf = raw_record.get("tnf")
        tnf_num = raw_tnf if is_strict_int(raw_tnf) else None
        tnf_label = TNF_LABELS.get(tnf_num, "Desconocido") if tnf_num is not None else "no disponible"
        rec_type = sanitize_text(raw_record.get("type"), 64) or "no disponible"
        # Con termux-nfc se usa el campo URI reconstruido para URLs.
        uri = sanitize_text(raw_record.get("URI"), MAX_URI_LEN) or None
        mime = sanitize_text(raw_record.get("mime"), 128) or None
        record_info = {
            "tnf": tnf_num,
            "tnfLabel": tnf_label,
            "type": rec_type,
            "uri": uri,
            "mime": mime,
        }

    return {
        "uid": format_uid(data.get("id")),
        "typeTag": sanitize_text(data.get("typeTag"), 128) or "no disponible",
        "maxSize": max_size_val,
        "techList": tech_list,
        "record": record_info,
    }


def print_report(info: dict) -> None:
    print(f"UID:        {info['uid']}")
    print(f"Tipo tag:   {info['typeTag']}")
    size = info["maxSize"]
    print(f"Capacidad:  {f'{size} bytes' if size is not None else 'no disponible'}")

    techs = info["techList"]
    print(f"Tech list:  {', '.join(techs) if techs else 'ninguna reportada'}")

    record = info["record"]
    if not record:
        print("Registro:   no incluido en la lectura")
        return

    tnf_val = record["tnf"]
    tnf_str = f"{tnf_val} ({record['tnfLabel']})" if tnf_val is not None else str(record["tnfLabel"])
    print(f"TNF:        {tnf_str}")
    print(f"Type:       {record['type']}")
    if record["uri"]:
        print(f"URI:        {record['uri']}")
    if record["mime"]:
        print(f"MIME:       {record['mime']}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspecciona metadatos y registro NDEF básico de un tag NFC en solo lectura."
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Lee el JSON desde stdin en lugar de invocar termux-nfc.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Imprime el resumen saneado en formato JSON.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        help="Segundos máximos de espera al usar termux-nfc (por defecto: 30).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if args.timeout < 1 or args.timeout > 120:
        print("Error: --timeout debe estar entre 1 y 120 segundos.", file=sys.stderr)
        return 1

    try:
        raw = read_from_stdin() if args.stdin else read_from_termux(args.timeout)
        info = parse_tag_data(raw)
    except (RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print_report(info)
    return 0


if __name__ == "__main__":
    sys.exit(main())
