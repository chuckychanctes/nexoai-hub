from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api.v1.router import api_router
from backend.core.config import BASE_DIR, Settings, settings
from backend.core.exceptions import register_exception_handlers
from backend.core.logging import logger
from backend.middleware.request_logger import RequestLoggerMiddleware
from backend.services.system_service import get_health_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "Iniciando %s v%s",
        settings.app_name,
        settings.app_version,
    )

    yield

    logger.info("Deteniendo NexoAI Hub")


def create_app(app_settings: Settings = settings) -> FastAPI:
    """Crea y configura la instancia principal de FastAPI."""
    is_production = app_settings.app_env == "production"

    application = FastAPI(
        title=app_settings.app_name,
        description=(
            "Plataforma modular de integracion de APIs, MCP e inteligencia artificial."
        ),
        version=app_settings.app_version,
        debug=False if is_production else app_settings.debug,
        docs_url=None if is_production else "/docs",
        redoc_url=None if is_production else "/redoc",
        openapi_url=None if is_production else "/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(RequestLoggerMiddleware)

    register_exception_handlers(application)

    application.include_router(
        api_router,
        prefix=app_settings.api_prefix,
    )

    frontend_dir = BASE_DIR / "frontend"
    if frontend_dir.exists():
        application.mount(
            "/static",
            StaticFiles(directory=frontend_dir),
            name="static",
        )

    @application.get("/admin", tags=["Panel"], include_in_schema=False)
    def admin_panel():
        return FileResponse(frontend_dir / "pages" / "index.html")

    @application.get("/", tags=["General"])
    def inicio():
        return {
            "nombre": app_settings.app_name,
            "version": app_settings.app_version,
            "mensaje": "Bienvenido a NexoAI Hub",
            "entorno": app_settings.app_env,
            "estado": "online",
        }

    @application.get("/health", tags=["Sistema"])
    def health():
        return get_health_status()

    return application


app = create_app()
