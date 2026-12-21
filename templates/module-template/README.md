# Nombre del módulo

Descripción corta de qué tarea ejecuta el módulo al acercar el tag NFC y para qué caso de uso sirve.

| Campo | Valor |
| :--- | :--- |
| **Ejecutor(es)** | `termux` *(u otro: `http-webhook`, `linux-usb`, app puente)* |
| **Nivel de riesgo** | `low` *(ajustar según `SECURITY.md`: `low`, `medium` o `high`)* |
| **Tag mínimo** | `NTAG213` (>= 144 bytes) |
| **¿Escribe en el tag?** | No |

## Qué hace

Explica el flujo completo: desde que el dispositivo detecta el tag hasta la acción final esperada.

## Referencias de investigación (opcional)

Describe si para realizar este módulo tuviste que investigar, explica lo que aprendiste y lista tus fuentes.

## Requisitos y dependencias

- Dispositivo/entorno compatible (por ejemplo, Android con Termux + Termux:API).
- Dependencias exactas:
  - `termux-api`
  - `python3`

## Cómo grabar el tag NFC

Configura un único registro NDEF con estos valores:

| Campo NDEF | Valor |
| :--- | :--- |
| **TNF** | `1` (*Well-Known*) |
| **Type** | `U` (*URI*) |
| **Ejemplo** | `https://ejemplo.dev/accion` |

**Opción A — Con `termux-nfc`:**

```bash
termux-nfc -w -t "[https://ejemplo.dev/accion](https://ejemplo.dev/accion)"
```

**Opción B — Con app móvil (ej. NFC Tools):**

1. Elige *Escribir → Añadir un registro → URL / URI*.
2. Introduce `https://ejemplo.dev/accion`.
3. Acerca el tag y confirma la escritura (no actives protección de solo lectura salvo que sepas que es irreversible).

## Cómo ejecutarlo / dispararlo

```bash
python3 run.py
```

*(Si el módulo se dispara automáticamente con Termux:Tasker, MacroDroid, HTTP Shortcuts o un lector USB, describe aquí el disparador exacto.)*

## Configuración (opcional)

Lista variables de entorno o parámetros configurables. Nunca pongas credenciales reales en el tag ni en este archivo.

- `EJEMPLO_VAR`: descripción breve (valor por defecto: `...`).

## Seguridad

- **Nivel de riesgo:** `low`
- **Datos visibles en el tag:** únicamente la URI `https://ejemplo.dev/accion` (legible por cualquier dispositivo NFC). No almacena secretos ni datos personales.
- **Permisos y red:** requiere acceso NFC vía `Termux:API`. No realiza conexiones de red ni pide `root`/`sudo`.
- **Validaciones:** el script verifica el esquema `https`, un host permitido (`ALLOWED_HOSTS`), ausencia de credenciales/puerto inesperado y formato de ruta antes de usar el dato leído.
- **Reversión / desactivación:** borra la carpeta del módulo o sobrescribe el tag con un registro vacío.
- **Advertencias / excepciones:** ninguna *(si el módulo usa `PWD`/`PACK`, escritura en tag o escucha en LAN, indícalo aquí arriba)*.

## Pruebas realizadas

- **Dispositivo / SO:** *(ej. Android 15, Termux 0.118)*
- **Tag probado:** *(ej. NTAG215, 492 bytes)*
- **Resultado:** *(salida o comportamiento observado)*
