from fastapi import APIRouter

from backend.api.v1.endpoints import (
    ai,
    api_keys,
    auth,
    email,
    machine,
    meta,
    modules,
    project_members,
    projects,
    system,
    video_platforms,
    voice,
    whatsapp,
)

api_router = APIRouter()

api_router.include_router(system.router)
api_router.include_router(modules.router)
api_router.include_router(projects.router)
api_router.include_router(auth.router)
api_router.include_router(project_members.router)
api_router.include_router(api_keys.router)
api_router.include_router(machine.router)
api_router.include_router(email.router)
api_router.include_router(whatsapp.router)
api_router.include_router(whatsapp.webhook_router)
api_router.include_router(meta.router)
api_router.include_router(video_platforms.router)
api_router.include_router(ai.router)
api_router.include_router(voice.router)
