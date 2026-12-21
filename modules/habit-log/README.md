# habit-log

Registra el cumplimiento de tus hábitos con un simple contacto NFC.

| Campo | Valor |
| :--- | :--- |
| **Ejecutor(es)** | `macrodroid` con Google Sheets + Apps Script |
| **Nivel de riesgo** | `medium` |
| **Tag mínimo** | `NTAG213` |
| **¿Escribe en el tag?** | No. Solo se graba una vez al **configurar el hábito**; el uso diario es de solo lectura. |

## Qué hace

Al hacer contacto NFC, MacroDroid detecta el evento y ejecuta lo siguiente, en orden:

1. Identifica qué tag se disparó y lo asocia a un hábito específico (por ejemplo: `habit-agua` → `agua`, `habit-lectura` → `lectura`).
2. Toma el hábito y realiza una consulta `HTTP POST` (con token secreto y seguimiento de redirecciones) a la Web App de Google Apps Script vinculada al Google Sheet.
3. Apps Script valida el token, comprueba que el hábito esté en la lista permitida de la hoja `resumen`, aplica un antirrebote, añade la fila en `log` y responde en JSON.
4. MacroDroid parsea la respuesta y muestra una notificación según el estado de la operación.

## Referencias de investigación (opcional)

Para realizar este módulo se consultó la documentación oficial de [Google Apps Script](https://developers.google.com/apps-script/overview).

## Requisitos y dependencias

- Android con soporte NFC y **MacroDroid** instalado.
- Cuenta de Google con acceso a **Google Sheets** y **Google Apps Script**.
- Al menos un tag NFC reutilizable.
- Ajustes de Android para MacroDroid:
  - **Notificaciones:** activadas.
  - **Batería:** **Sin restricciones**, para evitar cierres en segundo plano.

## Cómo grabar el tag NFC

El tag NFC **nunca guarda la URL del script ni el token**, únicamente el identificador corto del hábito:

1. Abre **MacroDroid → Añadir macro** y nómbrala `NFC Habit Log`.
2. En **Disparadores**, pulsa **`+` → Conectividad → Etiqueta NFC**.
3. Elige escribir una etiqueta nueva, asigna un nombre con prefijo `habit-` (por ejemplo, `habit-agua`) y acerca el tag a la antena NFC del teléfono hasta confirmar la escritura.
4. Repite el paso anterior dentro de la **misma macro** para cada hábito adicional (por ejemplo, `habit-lectura`, `habit-entreno`).

Cada nombre sin el prefijo (`agua`, `lectura`, `entreno`) debe coincidir exactamente (en minúsculas y sin espacios) con una fila en `resumen!A2:A` de tu Google Sheet.

## Cómo ejecutarlo / dispararlo

La configuración inicial consta de tres pasos y luego basta acercar el teléfono desbloqueado al tag.

### 1. Preparar el Google Sheet

Crea una hoja de cálculo privada (por ejemplo, `nfc-habit-log`) con **Configuración regional y zona horaria** ajustadas a tu ubicación (**Archivo → Configuración → General**; opcionalmente activa *Usar siempre nombres de funciones en inglés*) y dos pestañas:

- **`log`** (inmoviliza la fila 1 y deja vacías las filas debajo):
  - Encabezados `A1:G1`: `timestamp_ms` | `iso_datetime` | `fecha` | `hora` | `habito` | `evento` | `origen`
  - Formatos sugeridos: `A` como número entero (`0`), `C` como `yyyy-mm-dd`, `D` como texto sin formato.
- **`resumen`**:
  - Encabezados `A1:F1`: `habito` | `meta_diaria` | `hoy` | `ultimos_7_dias` | `total_neto` | `estado_hoy`
  - Desde la fila 2 lista los IDs de hábito (columna `A`, en minúsculas) y su meta diaria (columna `B`).
  - Fórmulas para la fila 2 (arrastrar hacia abajo):
    - `C2`: `=COUNTIFS(log!$E$2:$E; A2; log!$C$2:$C; TODAY(); log!$F$2:$F; "log") - COUNTIFS(log!$E$2:$E; A2; log!$C$2:$C; TODAY(); log!$F$2:$F; "undo")`
    - `D2`: `=COUNTIFS(log!$E$2:$E; A2; log!$C$2:$C; ">="&(TODAY()-6); log!$C$2:$C; "<="&TODAY(); log!$F$2:$F; "log") - COUNTIFS(log!$E$2:$E; A2; log!$C$2:$C; ">="&(TODAY()-6); log!$C$2:$C; "<="&TODAY(); log!$F$2:$F; "undo")`
    - `E2`: `=COUNTIFS(log!$E$2:$E; A2; log!$F$2:$F; "log") - COUNTIFS(log!$E$2:$E; A2; log!$F$2:$F; "undo")`
    - `F2`: `=IF(C2>=B2; "Cumplido"; C2 & "/" & B2)`

*Si usas nombres de funciones en español, sustituye `COUNTIFS` → `CONTAR.SI.CONJUNTO`, `TODAY` → `HOY`, `IF` → `SI`, y `,` → `;` si tu región lo exige.*

### 2. Desplegar Google Apps Script

1. Dentro de la hoja, abre **Extensiones → Apps Script** y verifica en **Configuración del proyecto** que la zona horaria coincida con la de tu hoja.
2. Pega el contenido de `./apps-script/Code.gs` en el editor y guarda.
3. En **Configuración del proyecto → Propiedades del script**, añade `API_TOKEN` con un valor aleatorio seguro (mínimo 16 caracteres; por ejemplo, generado con `openssl rand -hex 24`).
4. Pulsa **Implementar → Nueva implementación → Aplicación web**:
   - **Ejecutar como:** `Yo`
   - **Quién tiene acceso:** `Cualquier persona`, *necesario para que MacroDroid haga el `POST` sin OAuth; la barrera es `API_TOKEN`*.
5. Autoriza el acceso y copia la URL terminada en `/exec`.

> Cada vez que edites el código, debes crear una **Nueva versión** en **Implementar → Gestionar implementaciones** para que la URL `/exec` tome los cambios.

Prueba rápida antes de pasar al móvil:

```bash
curl -sS -L "https://script.google.com/macros/s/<ID_IMPLEMENTACION>/exec" \
  -H "Content-Type: application/json" \
  -d '{"token":"<TU_API_TOKEN>","habito":"agua","evento":"log","origen":"curl-test"}'
```

### 3. Configurar la macro `NFC Habit Log` en MacroDroid

> Los nombres exactos de botones pueden variar según la versión e idioma de MacroDroid. Inserta siempre variables usando el botón **`...` (Magic Text)**.

1. **Variables locales** (dentro de la macro):
   - `habito` (Cadena)
   - `raw_response` (Cadena)
   - `http_code` (Entero)
   - `resp` (Diccionario, crear vacío)
2. **Acciones (en orden):**
   1. *(Opcional)* **Dispositivo → Vibrar (Zumbido Corto)** para confirmación inmediata al detectar el tag.
   2. **Condiciones / Bucles → Cláusula Si** usando la condición **Disparador ejecutado / disparado** (*Trigger Fired*):
      - **Si** disparó `Etiqueta NFC: habit-agua` → `habito` = `agua`.
      - **De otro modo Si** disparó `Etiqueta NFC: habit-lectura` → `habito` = `lectura`.
      - **De otro modo** → **Cancelar Acciones de la Macro** (`[Esta macro]`).
   3. **Interacciones web → Solicitud HTTP**:
      - **Metodo**: `POST`
      - **URL:** `{v=habit_api_url}`
      - **Cabecera:** `Content-Type: application/json`
      - **Seguir redirecciones:** **Activado**
      - **Timeout:** `20` segundos
      - **Cuerpo (application/json, texto):**
        ```json
        {"token":"{v=habit_api_token}","habito":"{lv=habito}","evento":"log","origen":"nfc-macrodroid"}
        ```
      - **Respuesta:** cuerpo en `raw_response` y código HTTP en `http_code`.
   4. **Validar respuesta:** **Si** `http_code != 200` → mostrar notificación `Sin conexión o error del servidor` y **Cancelar Acciones de la Macro**.
   5. **Analizar JSON y notificar:**
      - **Si** `resp[ok] = Verdadero` → `{lv=habito}: {lv=resp[hoy]} hoy`.
      - **De otro modo Si** `resp[error] = debounced` → `{lv=habito} ya registrado hace menos de 60 s`.
      - **De otro modo** → `Error en {lv=habito}: {lv=resp[error]}`.
3. **Guardar y activar** la macro. Para usarla, mantén la pantalla **encendida y desbloqueada** y acerca el teléfono al tag.

*(Opcional: para un botón **Deshacer**, crea una macro sin disparadores `NFC Habit Undo` que envíe el mismo `POST` con `"habito":"{v=ultimo_habito}"` y `"evento":"undo"`, y enlázala como botón en la notificación de éxito.)*

## Configuración (opcional)

Nunca pongas credenciales reales en el tag NFC, en este `README.md` ni dentro del repositorio.

**Propiedades del script en Apps Script:**
- `API_TOKEN`: secreto compartido de al menos 16 caracteres (obligatorio; sin valor por defecto).

**Constantes en `apps-script/Code.gs`:**
- `LOG_SHEET`: nombre de la pestaña de registro. Valor por defecto: `'log'`.
- `SUMMARY_SHEET`: nombre de la pestaña de resumen y *allowlist* dinámica en `A2:A`. Valor por defecto: `'resumen'`.
- `DEBOUNCE_MS`: ventana mínima entre dos `log` del mismo hábito en milisegundos. Valor por defecto: `60 * 1000`.
- `ID_RE`: expresión regular permitida para `habito` y `origen`. Valor por defecto: `/^[a-z0-9][a-z0-9_-]{0,31}$/`.

**Variables globales en MacroDroid:**
- `habit_api_url` *(Cadena)*: URL de implementación terminada en `/exec`.
- `habit_api_token` *(Cadena)*: mismo valor que `API_TOKEN` en Apps Script.

## Seguridad

- **Nivel de riesgo:** `medium`
- **Datos visibles en el tag:** únicamente un identificador corto (`habit-agua`, `habit-lectura`, etc.), legible por cualquier dispositivo NFC. No almacena la URL `/exec`, el `API_TOKEN` ni datos personales.
- **Permisos y red:** requiere NFC, notificaciones y batería sin restricciones en MacroDroid. Realiza peticiones `HTTP POST` por HTTPS hacia `script.google.com`. No requiere `root`/`sudo`.
- **Validaciones:** el backend (`Code.gs`) bloquea peticiones `GET` (`doGet`), exige `API_TOKEN` en Propiedades del script comparado en tiempo constante (`safeEqual`), limita el cuerpo a `1024` bytes, valida JSON y tipos estrictamente, restringe `habito` y `origen` con `ID_RE` (evitando inyección de fórmulas `=`, `+`, `-`, `@`), acepta solo hábitos presentes en `resumen!A2:A` y eventos `log`/`undo`, toma `LockService` tras autenticar, aplica `debounce` de 60 s por hábito, bloquea `undo` si `hoy <= 0` y devuelve mensajes genéricos en excepciones.
- **Reversión / desactivación:** archiva o desactiva la implementación Web App en Apps Script, borra o rota `API_TOKEN`, elimina la macro y las variables globales en MacroDroid y (opcionalmente) sobrescribe los tags con un registro vacío.
- **Advertencias / excepciones:** la Web App requiere acceso *Cualquier persona* para permitir llamadas sin OAuth desde MacroDroid, por lo que la protección depende de mantener privados tanto el `API_TOKEN` como la URL `/exec`. No subas `API_TOKEN`, la URL real ni IDs de tu hoja al repositorio, ni exportes valores de variables globales al respaldar la macro. Los registros se almacenan en tu cuenta de Google Drive/Sheets. No es un módulo 100 % offline.

## Pruebas realizadas

- **Dispositivo / SO:** Motorola Moto G86 Android 17, MacroDroid v6.3.6.
- **Tag probado:** etiquetas NFC configuradas como `habit-agua` y `habit-lectura`.
- **Resultado:**
  - Prueba en MacroDroid: exitosamente, el macro envió reaccionó a la señal NFC, realizo la peticion y se guardo el log en el Sheet.
