from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query

from backend.schemas.common import APIResponse
from backend.schemas.video_platforms import (
    TikTokPublishRequest,
    VideoPlatformIntegrationCreate,
    YouTubePublishRequest,
)
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.video_platforms_service import VideoPlatformsService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/video",
    tags=["Integracion YouTube y TikTok"],
)


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_plataforma_video(
    project_id: UUID,
    data: VideoPlatformIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Integracion de video configurada",
        data=service.configure_integration(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_plataformas_video(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
    platform: Literal["youtube", "tiktok"] | None = Query(default=None),
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Integraciones de video",
        data=service.list_integrations(project_id, current_user, platform=platform),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_plataforma_video(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    service.delete_integration(project_id, integration_id, current_user)
    return APIResponse(message="Integracion de video eliminada")


@router.post(
    "/youtube/publish",
    response_model=APIResponse,
)
def publicar_youtube(
    project_id: UUID,
    data: YouTubePublishRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Solicitud de publicacion en YouTube procesada",
        data=service.publish_youtube_video(project_id, data, current_user),
    )


@router.get(
    "/{integration_id}/youtube/channel",
    response_model=APIResponse,
)
def consultar_canal_youtube(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
    max_results: int = Query(default=10, ge=1, le=50),
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Informacion del canal de YouTube",
        data=service.get_youtube_channel_and_videos(
            project_id,
            integration_id,
            current_user,
            max_results=max_results,
        ),
    )


@router.get(
    "/{integration_id}/youtube/videos/{video_id}/stats",
    response_model=APIResponse,
)
def estadisticas_video_youtube(
    project_id: UUID,
    integration_id: UUID,
    video_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Estadisticas de video en YouTube",
        data=service.get_youtube_video_stats(
            project_id,
            integration_id,
            video_id,
            current_user,
        ),
    )


@router.post(
    "/tiktok/publish",
    response_model=APIResponse,
)
def publicar_tiktok(
    project_id: UUID,
    data: TikTokPublishRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Solicitud de publicacion en TikTok procesada",
        data=service.publish_tiktok_video(project_id, data, current_user),
    )


@router.get(
    "/{integration_id}/tiktok/status/{publish_id}",
    response_model=APIResponse,
)
def estado_publicacion_tiktok(
    project_id: UUID,
    integration_id: UUID,
    publish_id: str,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VideoPlatformsService(db)
    return APIResponse(
        message="Estado de publicacion en TikTok",
        data=service.get_tiktok_publish_status(
            project_id,
            integration_id,
            publish_id,
            current_user,
        ),
    )
