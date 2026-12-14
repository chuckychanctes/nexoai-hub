from fastapi import APIRouter

from backend.api.v1.endpoints import (
    modules,
    projects,
    system,
)

api_router = APIRouter()

api_router.include_router(system.router)
api_router.include_router(modules.router)
api_router.include_router(projects.router)
