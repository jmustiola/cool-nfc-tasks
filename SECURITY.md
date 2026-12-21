# Política de Seguridad

Este repositorio reúne módulos comunitarios que vinculan etiquetas NFC físicas con scripts, automatizaciones, receptores HTTP y otros modelos de comunicación relacionados con procesos ejecutables. Dado que un objeto físico puede ser leído, alterado o sustituido por terceros, este documento establece una **base práctica de seguridad** pensada para proteger a usuarios y colaboradores sin frenar la experimentación.

Esta política es un documento vivo: se irá refinando junto con la comunidad a medida que surjan nuevos módulos, ejecutores y casos de uso.

## Alcance y fuera de alcance

**Dentro de alcance:**
- Automatización personal, prototipado, lectura/escritura NDEF y utilidades ejecutadas en Termux, Android (mediante apps puente), lectores USB en PC u otros entornos locales.
- Integraciones HTTP/webhook y mensajería ligera en redes locales o privadas.

**Fuera de alcance:**
- Control de acceso físico crítico, sistemas de pago, autenticación fuerte o almacenamiento de secretos.
- Emulación segura de tarjetas (HCE) y defensa frente a atacantes físicos con hardware especializado.

Los tags NFC Type 2 comunes (`NTAG213`, `NTAG215`, `NTAG216`) no ofrecen cifrado real en reposo ni autenticación criptográfica equivalente a `NTAG 424 DNA`, `DESFire` o llaves FIDO2.

## Modelo de amenaza básico

Cualquier persona con acceso físico a un tag puede leer su UID y contenido NDEF, sobrescribirlo si no está bloqueado, reemplazarlo por otro o clonar su UID. Por eso, todo módulo debe partir de una idea simple: **los datos leídos de un tag no son confiables por defecto**.

## Mínimos obligatorios (líneas rojas)

Todo módulo que entre al repositorio debe respetar estos cinco puntos:

1. **No ejecutar datos crudos del tag:** validar o sanear cualquier campo leído (`URI`, `payload`, `type`, `id`) antes de pasarlo a comandos o consultas. Prohibido introducirlo directamente en `eval()`, `exec()`, `os.system()`, `subprocess(..., shell=True)` o variables sin comillas en shell.
2. **Cero secretos en el tag:** no guardar API keys, tokens, contraseñas ni datos personales sensibles en la memoria NDEF. Las credenciales siempre deben configurarse localmente (variables de entorno, archivos `.env` ignorados en Git o la app puente).
3. **El UID no es autenticación:** puede usarse para identificar objetos (un libro, un disco, un puesto), pero nunca como única barrera para autorizar acciones sensibles.
4. **Código transparente:** prohibido el código ofuscado, los binarios precompilados sin fuente verificable, la telemetría oculta y las instrucciones tipo `curl | bash`.
5. **Sin bloqueos permanentes por defecto:** los *Lock Bits* de tags Type 2 son irreversibles. Ningún módulo debe bloquear un tag de forma permanente ni aplicar `PWD`/`PACK` automáticamente sin advertencia visible y acción explícita del usuario.

## Buenas prácticas recomendadas

No bloquean un PR por sí solas en fases tempranas, pero conviene aplicarlas siempre que el módulo lo amerite:

- **HTTP / webhooks y procesos en red:** escuchar por defecto en `127.0.0.1` o red/VPN privada, evitar acciones destructivas mediante peticiones `GET` y usar un token en cabecera HTTP (fuera del tag) cuando haya cambios de estado. Validar tamaño y formato básico del cuerpo recibido.
- **Mínimo privilegio y confirmación:** evitar `root`/`sudo` o permisos amplios si no hacen falta, y pedir confirmación antes de ejecutar acciones destructivas o cambios importantes en el sistema.
- **Escritura reversible y vista previa:** en módulos que graben tags, ofrecer un modo *dry-run* o mostrar qué se va a escribir antes de confirmar.
- **Particularidades del ejecutor:** en `termux-nfc`, preferir el campo `URI` validado en lugar de depender de `payload` cuando el registro sea una URL, para evitar errores por recorte.
- **Transparencia y reversión:** listar las dependencias principales, los destinos de red (si el módulo se conecta a servicios externos) y explicar cómo desactivar o revertir la configuración.

## Niveles de riesgo

Cada módulo debe indicar su nivel de riesgo orientativo en `manifest.json` y en su `README.md`:

| Nivel | Criterio | Qué cuidar especialmente |
| :--- | :--- | :--- |
| `low` | Lectura local, parseo NDEF, notificaciones, logs locales o abrir enlaces simples. | Validación básica de entrada. |
| `medium` | Escritura local, webhooks internos o escritura NDEF reversible. | Permisos claros y vista previa/aviso antes de grabar o sobrescribir. |
| `high` | Cambios relevantes en sistema/red, permisos elevados, credenciales externas o uso de `PWD`/bloqueo de tags. | Advertencia destacada en el `README.md`, confirmación explícita y revisión manual más cuidadosa. |

## Documentación mínima por módulo

Para mantener la contribución simple, basta con:

1. **En `manifest.json`:** incluir el nivel de riesgo y, solo si aplican, las banderas relevantes:
   ```json
   "security": {
     "riskLevel": "low"
   }
   ```
   *(Campos opcionales recomendados para `medium`/`high` o módulos con red/escritura: `writesTag`, `networkAccess`, `externalEndpoints`, `permissions` y `requiresConfirmation`.)*

2. **En `README.md`:** una sección breve `## Seguridad` con:
   - Nivel de riesgo (`low`, `medium` o `high`).
   - Qué datos quedan guardados y visibles en el tag.
   - Permisos o acceso a red requeridos (si los hay).
   - Advertencias o pasos para desactivar/revertir, si aplica.

## Experimentos y excepciones

Si un módulo educativo o de laboratorio necesita saltarse alguna recomendación (por ejemplo, una demo de `PWD`/`PACK` o escuchar en LAN local), basta con explicarlo en el Pull Request, ajustar el nivel de riesgo y dejar una advertencia clara al inicio de su sección `## Seguridad`.

## Reporte de vulnerabilidades

Evita publicar fallos explotables en *issues* o PRs públicos. Usa los **reportes privados de seguridad** de la plataforma donde esté alojado el repositorio (por ejemplo, *Security Advisories*) indicando:
- Módulo afectado y versión/commit.
- Ejecutor y tipo de tag usados.
- Pasos para reproducirlo e impacto estimado.

Este es un proyecto comunitario voluntario: los reportes se atienden según disponibilidad, buscando coordinar la corrección antes de hacer público el problema.

## Evolución de esta política

Esta guía busca crecer con el proyecto. Si encuentras una regla ambigua, demasiado estricta o insuficiente para un nuevo tipo de módulo o ejecutor, abre un Issue o un Pull Request proponiendo el ajuste y el motivo.

## Responsabilidad de uso

Cada usuario es responsable de revisar el código y los permisos de un módulo antes de vincularlo a etiquetas físicas, así como de probar primero en tags reutilizables no críticos.
