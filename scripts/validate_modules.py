#!/usr/bin/env python3
"""Validador ligero de contratos y reglas genéricas de seguridad para módulos NFC.

Alineado con las políticas de seguridad:
- Errores (bloqueantes): líneas rojas y contrato mínimo.
- Advertencias (no bloqueantes): buenas prácticas recomendadas y avisos NFC.
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from pathlib import Path

MODULES_DIR = Path("modules")
ALLOWED_RISK_LEVELS = {"low", "medium", "high"}
ALLOWED_NETWORK_ACCESS = {"none", "local", "lan", "internet"}
SUBPROCESS_FUNCS = {"run", "Popen", "call", "check_call", "check_output"}

DISALLOWED_BINARY_EXTS = {
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".bin",
    ".apk",
    ".jar",
    ".class",
    ".pyc",
}
SKIP_MAGIC_EXTS = {
    ".md",
    ".txt",
    ".json",
    ".yml",
    ".yaml",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".csv",
    ".py",
    ".sh",
    ".bash",
    ".js",
    ".ts",
    ".go",
}
BINARY_MAGIC = (
    b"\x7fELF",
    b"MZ",
    b"\xfe\xed\xfa\xce",
    b"\xfe\xed\xfa\xcf",
    b"\xcf\xfa\xed\xfe",
    b"\xce\xfa\xed\xfe",
)

RISK_HEADING_RE = re.compile(r"^##\s+Seguridad\b", re.IGNORECASE | re.MULTILINE)
PIPE_TO_SHELL_RE = re.compile(
    r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:sh|bash|zsh)\b",
    re.IGNORECASE,
)
SHELL_EVAL_RE = re.compile(r"(?:^|[;&|]\s*)eval\s+")
TERMUX_PAYLOAD_RE = re.compile(r"""(?:["']payload["']|\.payload\b)""")
TAG_LOCK_RE = re.compile(
    r"\b(?:lock[_\s-]?bits?|make_read_only|set_password|pwd_auth|pack_auth)\b",
    re.IGNORECASE,
)
BIND_ALL_RE = re.compile(r"""["']0\.0\.0\.0["']""")


class Reporter:
    def __init__(self) -> None:
        self.errors = 0
        self.warnings = 0
        self.in_gha = os.getenv("GITHUB_ACTIONS") == "true"

    def _emit(
        self, level: str, path: Path, message: str, line: int | None = None
    ) -> None:
        clean_msg = message.replace("\n", " ").strip()
        if self.in_gha:
            loc = f"file={path.as_posix()}"
            if line is not None:
                loc += f",line={line}"
            print(f"::{level} {loc}::{clean_msg}")
        else:
            pos = f"{path.as_posix()}:{line}" if line is not None else path.as_posix()
            print(f"[{level.upper()}] {pos}: {clean_msg}")

    def error(self, path: Path, message: str, line: int | None = None) -> None:
        self.errors += 1
        self._emit("error", path, message, line)

    def warning(self, path: Path, message: str, line: int | None = None) -> None:
        self.warnings += 1
        self._emit("warning", path, message, line)


def strip_fenced_blocks(text: str) -> str:
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif stripped.startswith(fence):
                fence = None
            continue
        if fence is None:
            lines.append(line)
    return "\n".join(lines)


def is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def check_manifest(module_dir: Path, rep: Reporter) -> None:
    manifest_path = module_dir / "manifest.json"
    if not manifest_path.is_file():
        rep.error(manifest_path, "Falta manifest.json en el módulo.")
        return

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        rep.error(manifest_path, f"manifest.json inválido: {exc}")
        return

    if not isinstance(data, dict):
        rep.error(manifest_path, "manifest.json debe contener un objeto JSON.")
        return

    security = data.get("security")
    if not isinstance(security, dict):
        rep.error(manifest_path, "Falta el objeto obligatorio 'security' en manifest.json.")
        return

    risk = security.get("riskLevel")
    if risk not in ALLOWED_RISK_LEVELS:
        rep.error(
            manifest_path,
            f"security.riskLevel inválido ({risk!r}); usa 'low', 'medium' o 'high'.",
        )

    for bool_key in ("writesTag", "requiresConfirmation"):
        if bool_key in security and not isinstance(security[bool_key], bool):
            rep.error(manifest_path, f"security.{bool_key} debe ser booleano.")

    if "networkAccess" in security and security["networkAccess"] not in ALLOWED_NETWORK_ACCESS:
        rep.error(
            manifest_path,
            "security.networkAccess debe ser 'none', 'local', 'lan' o 'internet'.",
        )

    for list_key in ("externalEndpoints", "permissions"):
        if list_key in security and not is_str_list(security[list_key]):
            rep.error(manifest_path, f"security.{list_key} debe ser una lista de strings.")

    # Advertencias suaves (no bloquean)
    if risk == "low" and security.get("writesTag") is True:
        rep.warning(
            manifest_path,
            "riskLevel 'low' con writesTag=true; considera usar 'medium' para escritura NDEF.",
        )
    if risk == "low" and security.get("networkAccess") == "internet":
        rep.warning(
            manifest_path,
            "riskLevel 'low' con networkAccess='internet'; evalúa si corresponde 'medium' o 'high'.",
        )
    if security.get("networkAccess") == "internet" and not security.get("externalEndpoints"):
        rep.warning(
            manifest_path,
            "networkAccess='internet' sin externalEndpoints; conviene declarar hosts de destino.",
        )
    if security.get("writesTag") is True and security.get("requiresConfirmation") is False:
        rep.warning(
            manifest_path,
            "writesTag=true sin confirmación previa; considera modo dry-run o confirmación.",
        )


def check_readme(module_dir: Path, rep: Reporter) -> None:
    readme_path = module_dir / "README.md"
    if not readme_path.is_file():
        rep.error(readme_path, "Falta README.md en el módulo.")
        return

    try:
        content = readme_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        rep.error(readme_path, f"No se pudo leer README.md en UTF-8: {exc}")
        return

    if not RISK_HEADING_RE.search(strip_fenced_blocks(content)):
        rep.error(readme_path, "README.md debe incluir la sección '## Seguridad'.")


def check_common_warnings(path: Path, text: str, comment_prefix: str, rep: Reporter) -> None:
    has_termux_nfc = "termux-nfc" in text
    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.lstrip()
        if stripped.startswith(comment_prefix):
            continue
        if BIND_ALL_RE.search(raw_line):
            rep.warning(
                path,
                "Bind a 0.0.0.0 detectado; SECURITY.md recomienda 127.0.0.1 o red privada por defecto.",
                lineno,
            )
        if has_termux_nfc and TERMUX_PAYLOAD_RE.search(raw_line):
            rep.warning(
                path,
                "Con termux-nfc, prefiere validar 'URI' para URLs en lugar de depender de 'payload'.",
                lineno,
            )
        if TAG_LOCK_RE.search(raw_line):
            rep.warning(
                path,
                "Referencia a bloqueo/PWD/PACK; verifica que no se active por defecto y adviértelo en ## Seguridad.",
                lineno,
            )


def check_python_file(path: Path, rep: Reporter) -> None:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, UnicodeDecodeError) as exc:
        rep.error(path, f"No se pudo leer el archivo Python: {exc}")
        return
    except SyntaxError as exc:
        rep.error(path, f"Error de sintaxis en Python: {exc.msg}", exc.lineno)
        return

    os_aliases: set[str] = set()
    os_direct: set[str] = set()
    sp_aliases: set[str] = set()
    sp_direct: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local = alias.asname or alias.name
                if alias.name == "os":
                    os_aliases.add(local)
                elif alias.name == "subprocess":
                    sp_aliases.add(local)
        elif isinstance(node, ast.ImportFrom):
            if node.module == "os":
                for alias in node.names:
                    if alias.name in {"system", "popen"}:
                        os_direct.add(alias.asname or alias.name)
            elif node.module == "subprocess":
                for alias in node.names:
                    if alias.name in SUBPROCESS_FUNCS:
                        sp_direct.add(alias.asname or alias.name)

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        is_subprocess = False

        if isinstance(func, ast.Name):
            if func.id in {"eval", "exec"}:
                rep.error(path, f"Uso de {func.id}() prohibido por SECURITY.md.", node.lineno)
            elif func.id in os_direct:
                rep.error(path, "Uso de os.system()/os.popen() prohibido por SECURITY.md.", node.lineno)
            elif func.id in sp_direct:
                is_subprocess = True
        elif isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
            if func.value.id in os_aliases and func.attr in {"system", "popen"}:
                rep.error(path, f"Uso de os.{func.attr}() prohibido por SECURITY.md.", node.lineno)
            elif func.value.id in sp_aliases and func.attr in SUBPROCESS_FUNCS:
                is_subprocess = True

        if is_subprocess:
            for kw in node.keywords:
                if kw.arg != "shell":
                    continue
                if isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    rep.error(
                        path,
                        "subprocess(..., shell=True) prohibido; usa una lista de argumentos sin shell.",
                        node.lineno,
                    )
                elif not (isinstance(kw.value, ast.Constant) and kw.value.value is False):
                    rep.warning(
                        path,
                        "Valor dinámico en subprocess(..., shell=...); revisa que no permita inyección.",
                        node.lineno,
                    )

    check_common_warnings(path, source, "#", rep)


def check_shell_file(path: Path, rep: Reporter) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        rep.error(path, f"No se pudo leer el script shell: {exc}")
        return

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        stripped = raw_line.lstrip()
        if stripped.startswith("#"):
            continue
        if PIPE_TO_SHELL_RE.search(raw_line):
            rep.error(path, "Patrón curl/wget | sh prohibido por SECURITY.md.", lineno)
        if SHELL_EVAL_RE.search(stripped):
            rep.error(path, "Uso de 'eval' en shell prohibido por SECURITY.md.", lineno)

    check_common_warnings(path, text, "#", rep)


def check_other_code_file(path: Path, rep: Reporter) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        rep.error(path, f"No se pudo leer el archivo de código: {exc}")
        return

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        if raw_line.lstrip().startswith("//"):
            continue
        if PIPE_TO_SHELL_RE.search(raw_line):
            rep.error(path, "Patrón curl/wget | sh prohibido por SECURITY.md.", lineno)

    check_common_warnings(path, text, "//", rep)


def check_module_files(module_dir: Path, rep: Reporter) -> None:
    for path in sorted(module_dir.rglob("*")):
        if not path.is_file() or path.name == ".gitkeep":
            continue

        suffix = path.suffix.lower()
        if suffix in DISALLOWED_BINARY_EXTS:
            rep.error(
                path,
                "Archivo binario o compilado no permitido sin fuente verificable (SECURITY.md).",
            )
            continue

        if suffix not in SKIP_MAGIC_EXTS:
            try:
                head = path.read_bytes()[:4]
            except OSError as exc:
                rep.error(path, f"No se pudo inspeccionar el archivo: {exc}")
                continue
            if any(head.startswith(sig) for sig in BINARY_MAGIC):
                rep.error(path, "Binario ejecutable detectado en el módulo (no permitido).")
                continue

        if suffix == ".py":
            check_python_file(path, rep)
        elif suffix in {".sh", ".bash"}:
            check_shell_file(path, rep)
        elif suffix in {".js", ".ts", ".go"}:
            check_other_code_file(path, rep)


def main() -> int:
    if not MODULES_DIR.exists():
        print("Directorio 'modules/' no existe aún; nada que validar.")
        return 0

    module_dirs = [
        entry
        for entry in sorted(MODULES_DIR.iterdir())
        if entry.is_dir() and not entry.name.startswith(".")
    ]
    if not module_dirs:
        print("No hay módulos en 'modules/' todavía; nada que validar.")
        return 0

    rep = Reporter()
    for module_dir in module_dirs:
        check_manifest(module_dir, rep)
        check_readme(module_dir, rep)
        check_module_files(module_dir, rep)

    print(
        f"Validación completada en {len(module_dirs)} módulo(s): "
        f"{rep.errors} error(es), {rep.warnings} advertencia(s)."
    )
    return 1 if rep.errors > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
