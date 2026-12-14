from fastapi import APIRouter

from backend.services.system_service import (
    get_health_status,
    get_system_info,
)

router = APIRouter(tags=["Sistema"])


@router.get("/info")
def informacion():
    return get_system_info()


@router.get("/system/health")
def estado_sistema():
    return get_health_status()
