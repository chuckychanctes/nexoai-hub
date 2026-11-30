from fastapi import FastAPI
from pydantic_settings import BaseSettings, SettingsConfigDict


# Configuración del sistema
class Settings(BaseSettings):
    app_name: str = "NexoAI Hub"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )


settings = Settings()


# Creación de la aplicación
app = FastAPI(
    title=settings.app_name,
    description="Plataforma de integración de APIs, MCP e IA.",
    version=settings.app_version,
    debug=settings.debug
)


# Ruta principal
@app.get("/", tags=["General"])
def inicio():
    return {
        "nombre": settings.app_name,
        "version": settings.app_version,
        "mensaje": "Bienvenido a NexoAI Hub",
        "entorno": settings.app_env,
        "estado": "online"
    }


# Estado del servidor
@app.get("/health", tags=["Sistema"])
def health():
    return {
        "status": "ok",
        "service": settings.app_name
    }


# Información de la plataforma
@app.get("/api/v1/info", tags=["Sistema"])
def informacion():
    return {
        "nombre": settings.app_name,
        "version": settings.app_version,
        "etapa": 1,
        "modulos": {
            "backend": "active",
            "mcp": "pending",
            "database": "pending",
            "integrations": "pending",
            "automations": "pending"
        }
    }