# NexoAI Hub

Plataforma modular de integración de APIs, inteligencia artificial, MCP y automatizaciones.

## Versión

`0.4.0` (en desarrollo)

## Estado del proyecto

- [x] Etapa 1: Preparación del entorno (`v0.1.0`)
- [x] Etapa 2: Backend principal y API REST (`v0.2.0`)
- [x] Etapa 3: Base de datos y persistencia (`v0.3.0`)
- [x] Etapa 4: Autenticación, seguridad, RBAC y API Keys (`v0.4.0`)
- [x] Etapa 5: Servidor MCP base (`stdio`, herramientas, recursos y prompts)
- [x] Etapa 6: Panel de administración web (`/admin`)
- [ ] Etapas 7 a 16: Integraciones, IA, voz/audio, webhooks, n8n y despliegue

## Tecnologías

- Python 3.13
- FastAPI + Uvicorn
- SQLAlchemy 2 + SQLite + Alembic
- PyJWT + Argon2 (`pwdlib`)
- MCP (`FastMCP`)
- Pytest + Ruff

## Instalación en Windows

Crear y activar el entorno virtual:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Instalar dependencias:

```powershell
python -m pip install -r requirements.lock.txt
```

Crear configuración local y generar un `JWT_SECRET_KEY` de al menos 64 caracteres:

```powershell
Copy-Item .env.example .env
```

Aplicar migraciones de base de datos:

```powershell
python -m alembic upgrade head
```

## Ejecutar el servidor API y Panel Web

```powershell
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```

URLs disponibles en desarrollo:

- API: `http://127.0.0.1:8000/`
- Health: `http://127.0.0.1:8000/health`
- Panel de administración: `http://127.0.0.1:8000/admin`
- Swagger: `http://127.0.0.1:8000/docs` (deshabilitado cuando `APP_ENV=production`)
- ReDoc: `http://127.0.0.1:8000/redoc` (deshabilitado cuando `APP_ENV=production`)

## Ejecutar el Servidor MCP (`stdio`)

```powershell
python -m mcp_server.server
```

## Pruebas y calidad de código

```powershell
python -m ruff check .
python -m pytest -v
```

## Seguridad

- No subir archivos `.env`, bases de datos locales (`data/*.db`), logs ni credenciales a Git.
- Consultar [docs/SECURITY.md](docs/SECURITY.md) para el detalle de controles activos.
