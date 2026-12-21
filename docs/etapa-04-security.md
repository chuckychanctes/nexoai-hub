# NexoAI Hub — Etapa 4: Seguridad, autenticación y autorización

Versión: `0.4.0`

## Objetivo

Implementar autenticación de usuarios, control de acceso basado en roles por proyecto (RBAC), acceso programático mediante API Keys con scopes y endurecimiento de seguridad del backend.

## Funcionalidades implementadas

### 1. Usuarios y contraseñas
- Modelo `User` (`users`) con identificador UUID, correo único, estado `is_active` y bandera `is_superuser`.
- Hash de contraseñas con **Argon2id** mediante `pwdlib`.
- Prevención de auto-asignación de `is_superuser` en el registro público (`POST /api/v1/auth/register`).
- Verificación constante con hash dummy para usuarios inexistentes y mensajes genéricos en login.

### 2. Autenticación JWT
- Tokens firmados con `HS256`, `JWT_SECRET_KEY` mínimo de 64 caracteres, `iss`, `aud` y expiración configurable (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`).
- Endpoints:
  - `POST /api/v1/auth/register`
  - `POST /api/v1/auth/login` (OAuth2 password flow)
  - `GET /api/v1/auth/me`
- Cabeceras `Cache-Control: no-store` y `Pragma: no-cache` en respuestas de autenticación.

### 3. Roles y permisos por proyecto (RBAC)
- Tabla `project_members` con restricción única `(user_id, project_id)` y roles válidos: `owner`, `admin`, `operator`, `viewer`.
- Matriz de permisos en `backend/security/permissions.py` con comportamiento **Fail Closed** ante roles desconocidos (`403 PERMISSION_DENIED`).
- Aislamiento estricto por proyecto: usuarios ajenos reciben `404 PROJECT_NOT_FOUND`.
- Gestión de miembros en `/api/v1/projects/{project_id}/members`.

### 4. API Keys para aplicaciones externas
- Modelo `APIKey` (`api_keys`) con prefijo `nxh_`, identificador público `key_id` (16 hex), secreto URL-safe y almacenamiento exclusivo del hash **SHA-256**.
- Scopes disponibles (`APIKeyScope`): `project:read`, `integrations:read`, `automations:read`, `automations:execute`.
- Administración en `/api/v1/projects/{project_id}/api-keys` (solo `owner` o `superuser`, con `Cache-Control: no-store`).
- Consumo externo en `/api/v1/machine/projects/{project_id}` mediante cabecera `X-API-Key`.

### 5. Fortalecimiento de seguridad (Bloque 6.1.5)
- **Configuración:** validación de `app_env`, `app_port`, `log_level`, `hide_input_in_errors=True` y bloqueo de `debug=True`, `database_echo=True` o `log_level=DEBUG` en `production`.
- **Logs y errores:** `SensitiveDataFilter` en `backend/core/logging.py` para redactar tokens `Bearer`, API Keys `nxh_...` y secretos; correlación por `request_id` en errores `500` sin exponer trazas al cliente.
- **FastAPI y cabeceras HTTP:** desactivación de `/docs`, `/redoc` y `/openapi.json` en `production`; cabeceras `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y `Referrer-Policy: no-referrer`.

## Scripts administrativos

- `python -m scripts.create_superuser`
- `python -m scripts.reset_password`
