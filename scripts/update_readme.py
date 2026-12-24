#!/usr/bin/env python3
"""
Genera y actualiza la tabla de módulos dentro del README.md
a partir de los manifest.json encontrados en modules/.
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path

MODULES_DIR = Path("modules")
README_PATH = Path("README.md")
START_MARKER = "<!-- MODULES:START -->"
END_MARKER = "<!-- MODULES:END -->"


@dataclass
class ModuleManifest:
    folder: str
    name: str
    version: str
    description: str
    executors: str
    risk_level: str


def get_module_manifest(module_dir: Path) -> ModuleManifest | None:
    manifest_path = module_dir / "manifest.json"
    if not manifest_path.is_file():
        print(f"Error en {manifest_path}: Falta manifest.json en el módulo.", file=sys.stderr)
        return None

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"Error en {manifest_path}: manifest.json inválido: {exc}", file=sys.stderr)
        return None

    if not isinstance(data, dict):
        print(f"Error en {manifest_path}: manifest.json debe contener un objeto JSON.", file=sys.stderr)
        return None

    name = data.get("name")
    version = data.get("version")
    description = data.get("description")
    executors = data.get("executors")
    security = data.get("security")

    errors: list[str] = []

    if not name or not str(name).strip():
        errors.append("Falta el campo 'name' o está vacío")

    if not version or not str(version).strip():
        errors.append("Falta el campo 'version' o está vacío")

    if not description or not str(description).strip():
        errors.append("Falta el campo 'description' o está vacío")

    if not isinstance(executors, list) or not executors or not all(
        isinstance(i, str) and i.strip() for i in executors
    ):
        errors.append("Falta el campo 'executors' o contiene valores inválidos")

    risk = None
    if not isinstance(security, dict):
        errors.append("Falta el campo 'security' o no es un objeto")
    else:
        risk = security.get("riskLevel")
        if not risk or not str(risk).strip():
            errors.append("Falta el campo 'riskLevel' dentro de 'security'")

    if errors:
        print(f"Errores en el manifest.json del módulo '{module_dir.name}':", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return None

    return ModuleManifest(
        folder=module_dir.name,
        name=str(name).strip(),
        version=str(version).strip(),
        description=str(description).strip(),
        executors=", ".join(i.strip() for i in executors),
        risk_level=str(risk).strip(),
    )


def render_modules_table(modules: list[ModuleManifest]) -> str:
    lines = [
        "| Módulo | Versión | Descripción | Ejecutores | Riesgo |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for m in modules:
        link = f"[{m.name}](modules/{m.folder}/)"
        lines.append(
            f"| {link} | `{m.version}` | {m.description} | {m.executors} | `{m.risk_level}` |"
        )
    return "\n".join(lines)


def update_readme(content_block: str) -> bool:
    if not README_PATH.is_file():
        print(f"Error: No se encontró {README_PATH}.", file=sys.stderr)
        return False

    readme = README_PATH.read_text(encoding="utf-8")
    start_idx = readme.find(START_MARKER)
    end_idx = readme.find(END_MARKER)

    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        print(
            f"Error: No se encontraron los marcadores {START_MARKER} y {END_MARKER} en {README_PATH}.",
            file=sys.stderr,
        )
        return False

    before = readme[: start_idx + len(START_MARKER)]
    after = readme[end_idx:]
    updated = f"{before}\n\n{content_block}\n\n{after}"

    if updated != readme:
        README_PATH.write_text(updated, encoding="utf-8")
        print("README.md actualizado correctamente.")
    else:
        print("README.md ya estaba actualizado; sin cambios.")

    return True


def main() -> int:
    if not MODULES_DIR.exists():
        print("Directorio 'modules/' no existe aún; nada que generar.")
        return 0

    module_dirs = [
        entry
        for entry in sorted(MODULES_DIR.iterdir())
        if entry.is_dir() and not entry.name.startswith(".")
    ]
    if not module_dirs:
        print("No hay módulos en 'modules/' todavía; nada que generar.")
        return 0

    modules: list[ModuleManifest] = []
    has_errors = False

    for module_dir in module_dirs:
        manifest = get_module_manifest(module_dir)
        if manifest is None:
            has_errors = True
        else:
            modules.append(manifest)

    if has_errors:
        print("Abortando actualización del README debido a errores en uno o más módulos.", file=sys.stderr)
        return 1

    table_md = render_modules_table(modules)
    if not update_readme(table_md):
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
