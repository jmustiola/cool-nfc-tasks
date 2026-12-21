## Resumen

Describe brevemente qué añade o cambia este Pull Request.

- **Issue relacionado (si aplica):** #

## Tipo de cambio

- [ ] Nuevo módulo en `modules/`
- [ ] Mejora o corrección en un módulo existente
- [ ] Documentación, plantillas o CI
- [ ] Propuesta de cambio en `SECURITY.md` o estándares

## Contexto del módulo *(omitir si solo cambia documentación/CI)*

- **Nombre del módulo:**
- **Ejecutor(es):** `termux` / `http-webhook` / `linux-usb` / otro
- **Nivel de riesgo:** `low` / `medium` / `high`
- **Tag mínimo probado:** (ej. `NTAG213`, `NTAG215`)
- **¿Escribe en el tag?:** Sí / No

## Pruebas realizadas

Indica cómo verificaste el cambio (entorno, hardware/tag real y resultado). Si solo es documentación o plantillas, márcalo aquí.

- **Entorno / dispositivo:**
- **Resultado observado:**

## Mínimos obligatorios de seguridad (`SECURITY.md`)

*(Marca `N/A` o explica abajo si este PR no añade ni modifica código de módulos.)*

- [ ] Los datos leídos del tag se validan/sanean antes de usarse.
- [ ] No se almacenan secretos, tokens, contraseñas ni datos personales en el tag ni en el repositorio.
- [ ] El UID no se usa como único mecanismo de autenticación.
- [ ] Código transparente (sin ofuscación, binarios sin fuente, telemetría oculta ni `curl | bash`).
- [ ] No activa bloqueos permanentes (*Lock Bits*) ni `PWD`/`PACK` por defecto sin advertencia visible y acción explícita.
- [ ] `manifest.json` incluye `security.riskLevel` y `README.md` contiene la sección `## Seguridad`.

## Buenas prácticas recomendadas *(si aplican)*

- [ ] En módulos `http`/`webhook`: escucha en `127.0.0.1` o red privada, sin efectos destructivos por `GET` y con token en cabecera para acciones con estado.
- [ ] En módulos que graban tags: incluye modo vista previa (*dry-run*) o confirmación antes de escribir.
- [ ] En `termux-nfc`: usa el campo `URI` validado para URLs en lugar de depender de `payload`.
- [ ] Se listan dependencias principales, destinos de red (si existen) y cómo revertir/desactivar la configuración.

## Experimentos, excepciones o notas para revisión

Si este módulo se aparta de alguna recomendación, explica el motivo aquí y confirma que añadiste la advertencia al inicio de su sección `## Seguridad`.
