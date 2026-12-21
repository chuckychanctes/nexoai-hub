from uuid import UUID

from fastapi import APIRouter, Response

from backend.schemas.api_key import APIKeyCreate
from backend.schemas.common import APIResponse
from backend.security.dependencies import (
    CurrentUser,
    DatabaseSession,
)
from backend.services.api_key_service import APIKeyService

router = APIRouter(
    prefix="/projects/{project_id}/api-keys",
    tags=["API Keys"],
)


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def crear_api_key(
    project_id: UUID,
    data: APIKeyCreate,
    response: Response,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    service = APIKeyService(db)

    result = service.create_api_key(
        project_id,
        data,
        current_user,
    )

    return APIResponse(
        message="API Key creada correctamente",
        data=result,
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_api_keys(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = APIKeyService(db)

    result = service.list_api_keys(
        project_id,
        current_user,
    )

    return APIResponse(
        message="Listado de API Keys",
        data=result,
    )


@router.get(
    "/{api_key_id}",
    response_model=APIResponse,
)
def obtener_api_key(
    project_id: UUID,
    api_key_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = APIKeyService(db)

    result = service.get_api_key(
        project_id,
        api_key_id,
        current_user,
    )

    return APIResponse(
        message="API Key encontrada",
        data=result,
    )


@router.delete(
    "/{api_key_id}",
    response_model=APIResponse,
)
def revocar_api_key(
    project_id: UUID,
    api_key_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = APIKeyService(db)

    result = service.revoke_api_key(
        project_id,
        api_key_id,
        current_user,
    )

    return APIResponse(
        message="API Key revocada correctamente",
        data=result,
    )
