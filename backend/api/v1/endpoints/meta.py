from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query

from backend.schemas.common import APIResponse
from backend.schemas.meta import (
    FacebookPublishRequest,
    InstagramPublishRequest,
    MetaIntegrationCreate,
)
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.meta_service import MetaService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/meta",
    tags=["Integracion Meta (Facebook e Instagram)"],
)


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_meta(
    project_id: UUID,
    data: MetaIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = MetaService(db)
    return APIResponse(
        message="Integracion de Meta configurada",
        data=service.configure_meta(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_meta(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = MetaService(db)
    return APIResponse(
        message="Integraciones de Meta",
        data=service.list_meta_integrations(project_id, current_user),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_meta(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = MetaService(db)
    service.delete_meta_integration(project_id, integration_id, current_user)
    return APIResponse(message="Integracion de Meta eliminada")


@router.post(
    "/facebook/publish",
    response_model=APIResponse,
)
def publicar_facebook(
    project_id: UUID,
    data: FacebookPublishRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = MetaService(db)
    return APIResponse(
        message="Solicitud de publicacion en Facebook procesada",
        data=service.publish_facebook_post(project_id, data, current_user),
    )


@router.get(
    "/{integration_id}/facebook/posts",
    response_model=APIResponse,
)
def listar_publicaciones_facebook(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
    limit: int = Query(default=10, ge=1, le=50),
):
    service = MetaService(db)
    return APIResponse(
        message="Publicaciones de Facebook",
        data=service.list_facebook_posts(
            project_id,
            integration_id,
            current_user,
            limit=limit,
        ),
    )


@router.post(
    "/instagram/publish",
    response_model=APIResponse,
)
def publicar_instagram(
    project_id: UUID,
    data: InstagramPublishRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = MetaService(db)
    return APIResponse(
        message="Solicitud de publicacion en Instagram procesada",
        data=service.publish_instagram_media(project_id, data, current_user),
    )


@router.get(
    "/{integration_id}/instagram/media",
    response_model=APIResponse,
)
def listar_medios_instagram(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
    limit: int = Query(default=10, ge=1, le=50),
):
    service = MetaService(db)
    return APIResponse(
        message="Medios de Instagram",
        data=service.list_instagram_media(
            project_id,
            integration_id,
            current_user,
            limit=limit,
        ),
    )


@router.get(
    "/{integration_id}/insights",
    response_model=APIResponse,
)
def obtener_insights_meta(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
    target: Literal["facebook", "instagram"] = Query(default="facebook"),
):
    service = MetaService(db)
    return APIResponse(
        message="Metricas de Meta",
        data=service.get_insights(
            project_id,
            integration_id,
            current_user,
            target=target,
        ),
    )
