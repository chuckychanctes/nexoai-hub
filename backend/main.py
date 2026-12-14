from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.v1.router import api_router
from backend.core.config import settings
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


app = FastAPI(
    title=settings.app_name,
    description=(
        "Plataforma modular de integracion de APIs, MCP e inteligencia artificial."
    ),
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan,
)


app.add_middleware(RequestLoggerMiddleware)

register_exception_handlers(app)

app.include_router(
    api_router,
    prefix=settings.api_prefix,
)


@app.get("/", tags=["General"])
def inicio():
    return {
        "nombre": settings.app_name,
        "version": settings.app_version,
        "mensaje": "Bienvenido a NexoAI Hub",
        "entorno": settings.app_env,
        "estado": "online",
    }


@app.get("/health", tags=["Sistema"])
def health():
    return get_health_status()
