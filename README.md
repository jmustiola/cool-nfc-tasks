# cool-nfc-tasks

⚡ Colección de módulos y automatizaciones listas para disparar tareas y flujos de trabajo con un toque NFC.

Cada módulo vive aislado con su código, su `manifest.json` y un `README.md` que indica qué registro NDEF grabar en el tag, cómo dispararlo y qué consideraciones de seguridad aplican.

## Módulos
<!-- MODULES:START -->

| Módulo | Versión | Descripción | Ejecutores | Riesgo |
| :--- | :--- | :--- | :--- | :--- |
| [habit-log](modules/habit-log/) | `0.1.0` | Registra en Google Sheets un hábito asociado a una etiqueta NFC. | macrodroid | `medium` |
| [lan-healthcheck](modules/lan-healthcheck/) | `0.1.0` | Verifica el estado de un grupo de servicios LAN definido en un perfil local mediante una etiqueta NFC con alias. | macrodroid, termux-tasker | `medium` |
| [nfc-wake-on-lan](modules/nfc-wake-on-lan/) | `0.1.0` | Enciende tus PCs por Wake On LAN usando una etiqueta NFC | macrodroid | `medium` |
| [tag-inspector](modules/tag-inspector/) | `0.1.0` | Lee e inspecciona de forma segura los metadatos y el registro NDEF básico de cualquier tag NFC mediante termux-nfc. | termux | `low` |

<!-- MODULES:END -->

## Ejecutores soportados

- **`termux`:** lectura/escritura con `termux-nfc` y automatización con Termux:Tasker.
- **`http-webhook`:** URL en el tag o peticiones hacia un servicio local/privado.
- **`linux-usb`:** lectores físicos (ej. ACR122U / PN532) con `nfcpy`.
- **Apps puente Android:** Tasker, MacroDroid o HTTP Shortcuts.

## Uso rápido

1. Clona el repositorio y entra en la carpeta del módulo que quieras probar:
   ```bash
   git clone https://github.com/jmustiola/cool-nfc-tasks.git
   cd cool-nfc-tasks/modules/tag-inspector
   ```
2. Sigue la sección **Cómo grabar el tag NFC** de su `README.md`.
3. Ejecuta el módulo según el ejecutor indicado (por ejemplo, `python3 run.py` en Termux).

## Estructura

```text
cool-nfc-tasks/
├── SECURITY.md                  # Política base de seguridad y niveles de riesgo
├── CONTRIBUTING.md              # Guía para aportar módulos y mejoras
├── scripts/
│   └── validate_modules.py      # Validador local y de CI
├── templates/
│   └── module-template/         # Plantilla base para nuevos módulos
├── modules/
│   └── tag-inspector/           # Módulos comunitarios aislados
└── .github/                     # Plantillas de Issues/PR y Actions
```

## Seguridad

Los tags NFC comunes (`NTAG213`/`215`/`216`) no cifran su memoria ni sirven como autenticación fuerte: todo dato leído se trata como entrada no confiable. Los módulos se clasifican en `low`, `medium` y `high` y pasan validaciones automáticas en cada Pull Request. Consulta [`SECURITY.md`](./SECURITY.md) para ver los mínimos obligatorios y cómo reportar vulnerabilidades en privado.

## Contribuir

Copia [`templates/module-template/`](./templates/module-template/) a `modules/<nombre-del-modulo>/`, documenta el formato NDEF y valida antes de abrir el PR:

```bash
python3 scripts/validate_modules.py
```

Revisa los detalles en [`CONTRIBUTING.md`](./CONTRIBUTING.md).
