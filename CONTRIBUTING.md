# Cómo contribuir a `cool-nfc-tasks`

Gracias por sumar ideas, mejoras o módulos. El objetivo de este repositorio es construir un catálogo comunitario y práctico de tareas disparadas por etiquetas NFC, manteniendo reglas claras pero ligeras para no frenar la experimentación y el aprendizaje.

Esta guía evoluciona junto con el proyecto: si ves algo confuso o innecesariamente rígido, abre un Issue usando la plantilla de mejora.

## Estructura del repositorio

```text
cool-nfc-tasks/
├── SECURITY.md
├── CONTRIBUTING.md
├── scripts/
│   └── validate_modules.py
├── templates/
│   └── module-template/
│       ├── README.md
│       ├── manifest.json
│       └── run.py
├── modules/
│   └── <nombre-del-modulo>/
└── .github/
    ├── CODEOWNERS
    ├── pull_request_template.md
    ├── ISSUE_TEMPLATE/
    └── workflows/
        └── pr-security.yml
```

## Formas de contribuir

- **Proponer un módulo:** abre un Issue con la plantilla `Proponer un módulo nuevo` para alinear el formato NDEF, el ejecutor y el riesgo antes de programar.
- **Añadir un módulo:** copia `templates/module-template/` a `modules/<nombre>/` y envía un Pull Request.
- **Mejorar módulos, documentación o políticas:** abre un Issue con `Propuesta de mejora o política` o envía un PR directo si el cambio es pequeño.
- **Reportar bugs:** usa la plantilla `Reportar un bug` con hardware/tag y logs saneados (sin secretos ni datos personales).
- **Reportar vulnerabilidades:** no uses issues públicos; repórtalas en privado desde *Security Advisories*, tal como indica `SECURITY.md`.

## Paso a paso para crear un módulo nuevo

1. **Haz un fork y crea una rama:**
   ```bash
   git checkout -b feat/mi-modulo
   ```

2. **Copia la plantilla base** usando un nombre descriptivo en `kebab-case`:
   ```bash
   cp -r templates/module-template modules/mi-modulo
   ```

3. **Completa `manifest.json`:**
   - El único campo obligatorio dentro de `security` es `riskLevel` (`low`, `medium` o `high`).
   - Completa los campos opcionales (`writesTag`, `requiresConfirmation`, `networkAccess`, `externalEndpoints`, `permissions`) cuando apliquen a tu módulo.

4. **Documenta el módulo en `README.md`:**
   - Incluye exactamente qué registro NDEF debe grabarse (`TNF`, tipo, ejemplo de `URI`/contenido y tamaño mínimo del tag).
   - Detalla el ejecutor objetivo (`termux`, `http-webhook`, `linux-usb`, app puente Android, etc.), dependencias y pasos de uso.
   - Mantén la sección fija `## Seguridad` fuera de bloques de código.

5. **Implementa la lógica:**
   - `run.py` es solo un punto de partida opcional en Python (`termux-nfc`). Puedes adaptarlo o reemplazarlo por Bash, Go, JS/TS o documentación de flujo según tu ejecutor.
   - Respeta las líneas rojas de `SECURITY.md`.

6. **Prueba en hardware real** siempre que sea posible (tag reutilizable no crítico) y anota el entorno y resultado en el PR.

## Validación local antes de abrir el PR

Puedes correr las mismas comprobaciones básicas del CI antes de subir tus cambios:

```bash
# 1. Contrato de módulos, sección ## Seguridad y reglas genéricas
python3 scripts/validate_modules.py

# 2. ShellCheck (si tu módulo incluye scripts .sh o .bash)
find modules/mi-modulo -type f \( -name "*.sh" -o -name "*.bash" \) -print0 \
  | xargs -0 -r shellcheck -S error
```

En los Pull Requests hacia `main`, el workflow ejecuta tres checks:
- **`Module contracts & ShellCheck`:** valida `manifest.json`, `## Seguridad`, líneas rojas en código, ausencia de binarios compilados y errores de ShellCheck.
- **`Secret scan (gitleaks)`:** busca tokens, contraseñas o API keys en los commits del PR.
- **`Python SAST advisory (Bandit)`:** aporta avisos de severidad media/alta en código Python para facilitar la revisión humana.

*(Las advertencias de buenas prácticas —por ejemplo, `0.0.0.0`, referencias a `PWD`/bloqueo o uso de `payload` junto a `termux-nfc`— no bloquean el merge, pero conviene justificarlas en la sección `## Seguridad` o en el PR.)*

## Convenciones rápidas

- **Carpetas de módulos:** minúsculas y guiones (`kebab-case`), sin espacios ni acentos.
- **Un propósito por PR:** evita mezclar un módulo nuevo con cambios no relacionados en `SECURITY.md`, `scripts/` o `.github/`.
- **Commits claros:** se sugiere el formato convencional (`feat(modules): ...`, `fix(mi-modulo): ...`, `docs: ...`).
- **Excepciones experimentales:** si un módulo educativo o de laboratorio necesita apartarse de alguna recomendación de `SECURITY.md`, explícalo en el PR y añade una advertencia al inicio de su sección `## Seguridad`.

## Checklist antes de enviar el PR

- El módulo vive en `modules/<nombre-en-kebab-case>/` con `manifest.json` y `README.md`.
- `python3 scripts/validate_modules.py` termina con código `0`.
- Probaste el flujo o indicaste claramente qué parte quedó pendiente de probar en hardware.
- Completaste la plantilla de Pull Request y eliminaste cualquier secreto o dato personal de ejemplos y logs.
