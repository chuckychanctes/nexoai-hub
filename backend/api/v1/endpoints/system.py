from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.session import get_db
from backend.schemas.common import APIResponse
from backend.security.dependencies import CurrentSuperuser
from backend.services.database_service import get_database_status
from backend.services.system_service import (
    get_health_status,
    get_system_info,
)

router = APIRouter(tags=["Sistema"])


@router.get("/info")
def obtener_informacion():
    return get_system_info()


@router.get("/system/health")
def estado_sistema():
    return get_health_status()


@router.get(
    "/system/database",
    response_model=APIResponse,
)
def estado_database(
    db: Annotated[Session, Depends(get_db)],
    current_user: CurrentSuperuser,
):
    return APIResponse(
        message="Base de datos operativa",
        data=get_database_status(db),
    )
