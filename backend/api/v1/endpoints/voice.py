from uuid import UUID

from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.schemas.voice import (
    ComposeVideoPlanRequest,
    SubtitleRequest,
    TTSRequest,
    VoiceIntegrationCreate,
)
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.voice_service import VoiceService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/voice",
    tags=["Voz, Audio y Multimedia"],
)


@router.get(
    "/capabilities",
    response_model=APIResponse,
)
def capacidades_multimedia(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Capacidades multimedia",
        data=service.get_capabilities(),
    )


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_voz(
    project_id: UUID,
    data: VoiceIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Integracion de voz configurada",
        data=service.configure_voice(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_integraciones_voz(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Integraciones de voz",
        data=service.list_voice_integrations(project_id, current_user),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_integracion_voz(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    service.delete_voice_integration(project_id, integration_id, current_user)
    return APIResponse(message="Integracion de voz eliminada")


@router.post(
    "/tts",
    response_model=APIResponse,
)
def sintetizar_voz(
    project_id: UUID,
    data: TTSRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Audio generado correctamente",
        data=service.synthesize_speech(project_id, data, current_user),
    )


@router.post(
    "/subtitles",
    response_model=APIResponse,
)
def generar_subtitulos(
    project_id: UUID,
    data: SubtitleRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Subtitulos SRT generados",
        data=service.generate_subtitles(project_id, data, current_user),
    )


@router.post(
    "/compose-plan",
    response_model=APIResponse,
)
def plan_composicion_video(
    project_id: UUID,
    data: ComposeVideoPlanRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = VoiceService(db)
    return APIResponse(
        message="Plan de composicion multimedia generado",
        data=service.build_video_composition_plan(project_id, data, current_user),
    )
