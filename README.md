# NexoAI Hub

Plataforma modular de integración de APIs,
inteligencia artificial, MCP y automatizaciones.

## Versión

0.1.0

## Estado del proyecto

Etapa 1 - Preparación del entorno.

## Tecnologías

- Python 3.12
- FastAPI
- Uvicorn
- Git
- Pytest

## Instalación en Windows

Crear el entorno virtual:

    py -3.12 -m venv .venv

Activar el entorno:

    .\.venv\Scripts\Activate.ps1

Instalar dependencias:

    python -m pip install -r requirements.lock.txt

Crear configuración local:

    Copy-Item .env.example .env

## Ejecutar el servidor

    python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

## URLs disponibles

- API: http://127.0.0.1:8000/
- Health: http://127.0.0.1:8000/health
- Swagger: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Pruebas

    python -m pytest -v

## Módulos futuros

- Servidor MCP
- Panel administrativo
- WhatsApp
- Instagram
- Facebook
- TikTok
- YouTube
- Correo electrónico
- Inteligencia artificial
- Voz y transcripción
- Automatizaciones n8n

## Seguridad

No compartir archivos .env, tokens ni credenciales.

## Estado

Proyecto en desarrollo.