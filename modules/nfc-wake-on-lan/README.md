# nfc-wake-on-lan

Enciende tus PCs por Wake On LAN usando una etiqueta NFC.

| Campo                   | Valor                     |
| :---------------------- | :------------------------ |
| **Ejecutor(es)**        | `macrodroid` + `webhooks` |
| **Nivel de riesgo**     | `medium`                  |
| **Tag mínimo**          | `NTAG213` (>= 144 bytes)  |
| **¿Escribe en el tag?** | No                        |

## Qué hace

Al hacer contacto NFC, se ejecuta lo siguiente en orden:

1. MacroDroid
   1. Identifica el alias corto almacenado en la etiqueta (por ejemplo, `wol:mypc` → `mypc`).
   2. Envía una petición HTTP `POST` a tu instancia del servicio de webhook (`POST http://<my-ip>:9000/hooks/wol`).
2. webhook
   1. Ejecuta el script `wol.sh` con el alias como parámetro (`wol.sh mypc`)
   2. Responde con el resultado de la ejecución
3. MacroDroid
   1. Recibe la respuesta y la muestra en una notificación

## Referencias de investigación (opcional)

- [Cómo Habilitar Wake-on-LAN (WoL) en Linux](https://adictosalinux.com/habilitar-wake-on-lan-linux/).

## Requisitos y dependencias

- Android con soporte NFC y **MacroDroid** instalado.
- Al menos un tag NFC reutilizable
- Una PC activa corriendo [webhook](https://github.com/adnanh/webhook) como servicio
- Dependiendo de tu SO, deberás adaptar el script o crear uno nuevo. En este caso se está ejecutando sobre Linux usando `wol` o `wakeonlan`

>[!IMPORTANT]
> Para más información sobre cómo habilitar WoL en tu PC consulta con las especificaciones de tu equipi, o directamente en la BIOS si tiene la opción para activarla. Puedes ver cómo hacer en Linux en [este enlace](https://adictosalinux.com/habilitar-wake-on-lan-linux/)

## Estructura del módulo

```text
modules/nfc-wake-on-lan/
├── manifest.json
├── README.md
├── wol.sh                 
├── hosts.conf
└── hooks.json
```

## Cómo grabar el tag NFC

El tag **nunca almacena MACs**, únicamente el alias corto:

1. En MacroDroid, abre tu macro y en **Disparadores** pulsa **`+` → Eventos de Dispositivo → Etiqueta NFC**.
2. Elige escribir una etiqueta nueva, asigna un nombre con formato `wol:<alias>` y acerca el tag a la antena NFC hasta confirmar la escritura.
3. Repite dentro de la **misma macro** para cada perfil adicional.

Cada `<alias>` debe coincidir con el nombre de un perfil asignado en `hosts.conf`.

## Formato de perfiles en `hosts.conf`

Archivo de texto plano con 4 columnas separadas por `|` (`nombre | mac | broadcast`).

```text
# nombre|mac|broadcast
mypc|aa:bb:cc:dd:ee:ff|192.168.2.255
pc2|ff:ee:dd:cc:bb:aa|192.168.2.255
```

## Cómo ejecutarlo / dispararlo

Consulta la documentación de [webhook](https://github.com/adnanh/webhook) para correrlo como servicio y configurarlo.

En este repo están los archivos:

- `hooks.json`: configuración de webhook
- `wol.sh`: script para disparar WoL
- `hosts.conf`: perfiles de dispositivos a despertar

>[!WARNING]
> Revisa el script `wol.sh` y cambia los parametros de ser necesario según tu instalación y configuración de `webhook`.

### Configurar la macro `NFC Wake On LAN` en MacroDroid

- **Disparadores:** etiquetas `wol:<alias>`.
- **Restricciones:** **Conectado a Wi-Fi**.
- **Acciones:**
   1. **Vibrar**.
   2. **Condicional Si, entonces:**
      1. **Disparador Activado:** `wol:<alias>` (ej. `mypc`)
      2. **Establecer variable local (Cadena)**: `wol-servicio = <alias>`
   3. **De otro modo:**
      1. **Cancelar Acciones de la Macro**
   4. **Solicitud HTTP (POST):** configura la petición al endpoint en la configuración `hooks.json` (cuerpo, cabeceras, etc.) y guarda la respuesta (`wol-response`) en una variable local
   5. **Mostrar notificación:** tipo texto con la variable de respuesta `wol-response`

## Configuración

Inspecciona las configuraciones y el script en [wol.sh](./wol.sh), [hooks.json](./hooks.json) y [hosts.conf](./hosts.conf)

## Seguridad

- **Nivel de riesgo:** `medium`
- **Datos visibles en el tag:** `wol:<alias>`.
- **Permisos y red:**
  - Solo MacroDroid: NFC, Wi-Fi y notificaciones. Solo red local.
- **Validaciones:**
  - La configuración `hooks.json` en este repo vine con validación por token en la cabecera. Se recomienda mantenerlo, y configurar MacroDroid para que injecte la cabecera con ese token.
- **Reversión / desactivación:** elimina las macros en MacroDroid. También puedes eliminar el servicio de webhook si lo deseas.

## Pruebas realizadas

- **Resultado en móvil con MacroDroid:** Se ejecutó exitosamente la macro, webhook y el script. La PC de prueba se encendió por WoL.
