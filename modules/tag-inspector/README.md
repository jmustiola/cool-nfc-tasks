# tag-inspector

Lee e inspecciona en modo **solo lectura** los metadatos básicos y el registro NDEF devueltos por `termux-nfc -r full`, mostrando una salida limpia y saneada en terminal o en JSON.

| Campo | Valor |
| :--- | :--- |
| **Ejecutor(es)** | `termux` |
| **Nivel de riesgo** | `low` |
| **Tag mínimo** | Cualquier tag con formato NDEF |
| **¿Escribe en el tag?** | No |

## Qué hace

1. Invoca `termux-nfc -r full` con un tiempo de espera configurable (`--timeout`, 30 s por defecto).
2. Valida la estructura JSON, detecta errores transitorios de lectura (como `"Wrong Technology"`) y elimina caracteres de control antes de imprimir nada en terminal.
3. Muestra el UID formateado con su longitud en bytes, `typeTag`, capacidad (`maxSize`), `techList`, `TNF` legible, `type`, `URI` (si existe) y `mime` (si aplica).

## Requisitos y dependencias

- Android con **Termux** y la app **Termux:API** instalada.
- Paquetes en Termux:
  - `termux-api`
  - `python3`

*En Linux/PC solo necesitas `python3` si pruebas con `--stdin`.*

## Cómo grabar el tag NFC

Este módulo no requiere un formato exclusivo: funciona con cualquier tag que ya tenga formato NDEF. Como ejemplo rápido, puedes grabar una URI:

| Campo NDEF | Valor |
| :--- | :--- |
| **TNF** | `1` (*Well-Known*) |
| **Type** | `U` (*URI*) |
| **Ejemplo** | `https://example.org` |

Con `termux-nfc`:

```bash
termux-nfc -w -t "https://example.org"
```

También se recomienda escribir etiquetas con herramientas para Android, como **NFC Tools**.

## Cómo ejecutarlo

**Lectura real en Termux:**

```bash
python3 run.py
```

Opciones útiles:

```bash
# Salida en JSON saneado
python3 run.py --json

# Esperar hasta 15 segundos por el tag
python3 run.py --timeout 15
```

**Prueba offline sin hardware (`--stdin`):**

```bash
echo '{"id":"04112233445566","typeTag":"org.nfcforum.ndef.type2","maxSize":492,"techList":["android.nfc.tech.NfcA","android.nfc.tech.Ndef"],"record":{"type":"U","tnf":1,"URI":"[https://example.org](https://example.org)","mime":null}}' | python3 run.py --stdin
```

## Ejemplo de salida

![Salida de tag-inspector ejecutado en Termux](./demo.jpeg)

*(En la captura el script aparece ejecutado como `run-nfc.py` durante las pruebas iniciales; el archivo final en el repositorio es `run.py`.)*

## Particularidades conocidas de `termux-nfc`

- Para registros de tipo URI (`TNF=1`, `type="U"`), `termux-nfc` puede recortar el inicio de su campo `payload`. Por eso este módulo lee únicamente el campo `URI` reconstruido por Android.
- Si el tag se acerca demasiado rápido o en mal ángulo, `termux-nfc` puede responder con `"Wrong Technology"`. Basta mantener el teléfono quieto unos instantes y reintentar.

## Seguridad

- **Nivel de riesgo:** `low`
- **Datos visibles en el tag:** depende del tag que inspecciones; este módulo nunca escribe ni modifica su memoria.
- **Permisos y red:** requiere acceso NFC vía `Termux:API`. No realiza conexiones de red, no guarda archivos locales y no solicita `root`/`sudo`.
- **Validaciones:** limita el tamaño de entrada (16 KB), valida el JSON y tipos de campo, y elimina caracteres de control antes de imprimir en terminal. No abre URLs ni ejecuta contenido proveniente del tag, y no usa el UID como autenticación.
- **Reversión / desactivación:** borra la carpeta `modules/tag-inspector/`. No deja cambios en el sistema ni en los tags.

## Pruebas realizadas

- **Dispositivo / entorno:** Motorola G86 con Termux y `termux-nfc -r full`.
- **Tag probado:** `NTAG215` (`org.nfcforum.ndef.type2`, 492 bytes).
- **Resultado:** pendiente de ejecutar `run.py` directamente en el dispositivo antes del merge; el formato de entrada coincide con la salida real verificada en `termux-nfc -r full` (incluyendo manejo del error `"Wrong Technology"`).
