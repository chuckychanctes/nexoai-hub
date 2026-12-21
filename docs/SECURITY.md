# Política y controles de seguridad — NexoAI Hub

## Controles implementados

1. **Gestión de secretos y configuración (`backend/core/config.py`):**
   - `JWT_SECRET_KEY` obligatorio (mínimo 64 caracteres) leído desde `.env`.
   - `hide_input_in_errors=True` en Pydantic Settings.
   - En `APP_ENV=production` se rechaza arrancar con `DEBUG=true`, `DATABASE_ECHO=true` o `LOG_LEVEL=DEBUG`.
2. **Contraseñas y tokens:**
   - Hashing con Argon2id (`pwdlib`).
   - JWT firmado con `HS256`, validación estricta de `exp`, `iss` y `aud`.
   - Cabeceras `Cache-Control: no-store` y `Pragma: no-cache` en `/auth/login`, `/auth/me`, creación de API Keys y endpoints `/machine`.
3. **Control de acceso (RBAC + API Keys):**
   - Aislamiento por proyecto y validación Fail Closed de roles.
   - API Keys almacenadas únicamente como hash SHA-256, verificadas con `hmac.compare_digest`, con expiración, revocación lógica y scopes.
4. **Logs, errores y cabeceras HTTP:**
   - Filtro `SensitiveDataFilter` en `nexoai` logger para redactar `Bearer`, `nxh_...` y credenciales.
   - Cabeceras `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Referrer-Policy: no-referrer`.
   - Documentación OpenAPI (`/docs`, `/redoc`, `/openapi.json`) deshabilitada automáticamente en `production`.

## Pendientes de seguridad planificados antes de producción

- Rate limiting en autenticación y endpoints `/machine`.
- Cifrado de credenciales de integraciones externas en base de datos (previo a Etapas 7–10).
- Invalidez/revocación explícita de sesiones JWT.
- Despliegue detrás de proxy inverso con HTTPS/TLS.
