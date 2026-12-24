# lan-healthcheck

Verifica el estado de un grupo de servicios en tu red local (LAN) con un toque NFC, usando un alias que apunta a un archivo de perfil local.

| Campo | Valor |
| :--- | :--- |
| **Ejecutor(es)** | `macrodroid` + `termux-tasker` |
| **Nivel de riesgo** | `medium` |
| **Tag mínimo** | `NTAG213` (>= 144 bytes) |
| **¿Escribe en el tag?** | No |

## Qué hace

Al hacer contacto NFC, se ejecuta lo siguiente en orden:

1. Identifica el alias corto almacenado en la etiqueta (por ejemplo, `health:homelab` → `homelab`).
2. Comprueba que el teléfono esté conectado a Wi-Fi para evitar esperar *timeouts* fuera de la LAN.
3. Lee el archivo local `profiles/<alias>.txt` y valida cada entrada contra rangos privados RFC 1918 y sufijos locales permitidos (`.lan`, `.local`, `.internal`, `.home.arpa`).
4. Ejecuta los chequeos configurados:
5. Muestra una única notificación resumida con el conteo de servicios `OK` y los fallos detectados.

## Referencias de investigación (opcional)

- [Especificación **RFC 1918** para rangos IPv4 privados](https://www.rfc-editor.org/info/rfc1918/).

## Requisitos y dependencias

**Comunes a ambos modos:**
- Android con soporte NFC y **MacroDroid** instalado.
- Al menos un tag NFC reutilizable
- **Termux** y **Termux:Tasker**
- `python` instalado en Termux (`pkg install python`).

## Estructura del módulo

```text
modules/lan-healthcheck/
├── manifest.json
├── README.md
├── check.py                 
├── termux-wrapper.sh        # Lanzador para ~/.termux/tasker/
└── profiles/
    └── example.txt          # Plantilla
```

## Cómo grabar el tag NFC

El tag **nunca almacena IPs, puertos ni nombres de dominio internos**, únicamente el alias corto:

1. En MacroDroid, abre tu macro y en **Disparadores** pulsa **`+` → Conectividad → Etiqueta NFC**.
2. Elige escribir una etiqueta nueva, asigna un nombre con formato `health:<alias>` y acerca el tag a la antena NFC hasta confirmar la escritura.
3. Repite dentro de la **misma macro** para cada perfil adicional.

Cada `<alias>` debe coincidir con el nombre de un archivo `<alias>.txt` (sin extensión) en minúsculas y cumplir `^[a-z0-9][a-z0-9_-]{0,31}$`.

## Formato de perfiles (`profiles/<alias>.txt`)

Archivo de texto plano con 4 columnas separadas por `|` (`nombre | tipo | destino | esperado`). Las líneas vacías y las que empiezan por `#` se ignoran.

```text
# nombre   | tipo  | destino                               | esperado
gitea      | http  | http://192.168.1.10:3000/api/healthz  | 200
portainer  | https | https://192.168.1.10:9443/api/status  | 200;insecure
postgres   | tcp   | 192.168.1.10:5432                     |
router     | icmp  | 192.168.1.1                           |
```

- **`http` / `https`:** códigos HTTP válidos separados por coma. Añade `;insecure` solo si ese servicio usa certificado autofirmado en LAN.
- **`tcp`:** `host:puerto`.
- **`icmp`:** exclusivamente IPv4 RFC 1918.

En Android, guarda tus perfiles reales en `~/storage/shared/nfc-health/profiles/` en Termux

## Cómo ejecutarlo / dispararlo

> **Importante:** no actives simultáneamente dos macros escuchando el mismo tag `health:<alias>`. Usa solo una a la vez durante pruebas o uso diario.

### Prueba rápida en PC / Linux (CLI)

```bash
python3 check.py example
# O indicando otra carpeta de perfiles:
python3 check.py example ./profiles
```

Salida esperada:
- Todo bien: `[example] 5/5 OK`
- Con fallos: `[example] 4/5 OK | FAIL: postgres (TCP timeout)`

`check.py` devuelve código `0` incluso si algún servicio falla y código `2` ante errores de uso, alias inválido o perfil inexistente/malformado.

---

### MacroDroid + Termux:Tasker

**Instalar scripts en Termux:**

```bash
pkg install python
termux-setup-storage
mkdir -p ~/.termux/tasker ~/storage/shared/nfc-health/profiles
cp check.py ~/.termux/tasker/check.py
cp termux-wrapper.sh ~/.termux/tasker/lan-healthcheck
chmod 700 ~/.termux/tasker/lan-healthcheck ~/.termux/tasker/check.py
```

**Habilitar comandos externos** en `~/.termux/termux.properties`:

```properties
allow-external-apps = true
```

y recargar con `termux-reload-settings`.

**Probar el lanzador antes de crear la macro** (copiando antes `profiles/example.txt` a `~/storage/shared/nfc-health/profiles/example.txt`):

```bash
~/.termux/tasker/lan-healthcheck example
```

**Configurar la macro `NFC HealthCheck (Termux)` en MacroDroid:**

- **Disparadores:** etiquetas `health:<alias>`.
- **Restricciones:** **Conectado a Wi-Fi** + **No se ha invocado recientemente** `3–5 s`.
- **Acciones:**
   1. **Vibrar**.
   2. **Disparador ejecutado / disparado** → fijar variable local `alias`.
   3. **Complementos → Termux:Tasker:** ejecutable `lan-healthcheck`, argumento `{lv=alias}`, **Bloquear próximas acciones hasta completar** activado, y guardar `%stdout` en `result`.
   4. **Mostrar notificación:** `{lv=result}`.

## Configuración (opcional)

No incluyas IPs reales de tu LAN ni credenciales en el tag, en este `README.md` ni en archivos versionados.

Variable de entorno:

```bash
# Por defecto en CLI: ./profiles
# Por defecto en termux-wrapper.sh: $HOME/storage/shared/nfc-health/profiles
LAN_HEALTH_PROFILES="$HOME/storage/shared/nfc-health/profiles"
```

Constantes en `check.py`:

```python
TIMEOUT_S = 3.0
MAX_SERVICES = 20
MAX_FILE_BYTES = 16384
MAX_WORKERS = 8
LOCAL_SUFFIXES = (".lan", ".local", ".internal", ".home.arpa")
```

Propiedad de Termux para el modo Termux:Tasker en `~/.termux/termux.properties`:

```properties
allow-external-apps = true
```

## Seguridad

- **Nivel de riesgo:** `medium`
- **Datos visibles en el tag:** únicamente `health:<alias>`.
- **Permisos y red:**
  - Solo MacroDroid: NFC, Wi-Fi, lectura de almacenamiento compartido y notificaciones. Solo red local.
  - Termux:Tasker: añade ejecución entre apps y `allow-external-apps = true`.
  - Sin `root`, sin `sudo` y sin salida a internet.
- **Validaciones:**
  - Alias validado con `ALIAS_RE` y ruta canónica.
  - Solo IPv4 `RFC 1918`: `10.0.0.0/8`, `172.16.0.0/12` y `192.168.0.0/16`. Bloquea IPs públicas, `127.0.0.0/8` y *link-local*, incluidos los dominios de `LOCAL_SUFFIXES` tras resolver.
- **Reversión / desactivación:** elimina las macros en MacroDroid y los perfiles en `/storage/emulated/0/nfc-health/profiles/`. En Termux:Tasker borra los scripts, cambia `allow-external-apps` a `false` en `~/.termux/termux.properties` y recarga la configuración. Opcionalmente sobrescribe los tags.
  ```bash
  rm -f ~/.termux/tasker/check.py ~/.termux/tasker/lan-healthcheck
  termux-reload-settings
  ```
- **Advertencias / excepciones:**
  - `allow-external-apps = true` permite que apps autorizadas invoquen scripts en `~/.termux/tasker/`. Úsalo solo si necesitas `tcp` o ejecución paralela.
  - El almacenamiento compartido es legible y editable por otras apps con permiso de archivos. En Termux:Tasker puedes aislar los perfiles en `~/.termux/tasker/profiles/` usando `LAN_HEALTH_PROFILES`.
  - `;insecure` desactiva la verificación TLS únicamente para esa entrada en `check.py`.


## Pruebas realizadas

- **CLI:** `python3 check.py example` en `modules/lan-healthcheck/`.
- **Resultado en móvil:** pendiente probar.
