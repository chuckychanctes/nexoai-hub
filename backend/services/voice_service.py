from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from backend.core.config import BASE_DIR
from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.voice import (
    ComposeVideoPlanRequest,
    SubtitleRequest,
    TTSRequest,
    VoiceIntegrationCreate,
    VoiceIntegrationSchema,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.voice import (
    ALLOWED_AUDIO_EXT,
    ALLOWED_IMAGE_EXT,
    ALLOWED_VIDEO_EXT,
    MAX_MEDIA_SIZE_BYTES,
    VoiceClient,
    VoiceProviderConfig,
    build_ffmpeg_compose_command,
    generate_srt_subtitles,
    is_ffmpeg_available,
    resolve_project_media_dir,
    validate_media_filename,
)

VOICE_PROVIDER = "voice_media"


def _to_voice_schema(integration: Integration) -> VoiceIntegrationSchema:
    cfg = integration.config
    return VoiceIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        voice_provider=cfg["voice_provider"],
        name=integration.name,
        default_voice=cfg.get("default_voice", "alloy"),
        base_url=cfg.get("base_url", ""),
        consent_confirmed=bool(cfg.get("consent_confirmed", False)),
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class VoiceService:
    def __init__(self, db: Session, client: VoiceClient | None = None):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.client = client or VoiceClient()

    def get_capabilities(self) -> dict:
        return {
            "ffmpeg_available": is_ffmpeg_available(),
            "max_media_size_bytes": MAX_MEDIA_SIZE_BYTES,
            "allowed_audio_extensions": sorted(ALLOWED_AUDIO_EXT),
            "allowed_video_extensions": sorted(ALLOWED_VIDEO_EXT),
            "allowed_image_extensions": sorted(ALLOWED_IMAGE_EXT),
        }

    def configure_voice(
        self,
        project_id: UUID,
        data: VoiceIntegrationCreate,
        user: User,
    ) -> VoiceIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        if not data.consent_confirmed:
            raise NexoAIException(
                message="Debe confirmar el consentimiento y derechos de uso de voz",
                status_code=400,
                code="VOICE_CONSENT_REQUIRED",
            )

        integration = Integration(
            project_id=project_id,
            provider=VOICE_PROVIDER,
            name=data.name,
            config={
                "voice_provider": data.provider,
                "default_voice": data.default_voice,
                "base_url": data.base_url,
                "consent_confirmed": True,
            },
            encrypted_credentials=encrypt_credentials({"api_key": data.api_key}),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_voice_schema(integration)

    def list_voice_integrations(
        self,
        project_id: UUID,
        user: User,
    ) -> list[VoiceIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        items = self.repository.list_by_project(project_id, provider=VOICE_PROVIDER)
        return [_to_voice_schema(item) for item in items]

    def delete_voice_integration(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
    ) -> None:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != VOICE_PROVIDER
        ):
            raise NexoAIException(
                message="Integracion de voz no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def synthesize_speech(
        self,
        project_id: UUID,
        data: TTSRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration = self.repository.get_by_id(data.integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != VOICE_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de voz no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        cfg = integration.config
        voice_config = VoiceProviderConfig(
            provider=cfg["voice_provider"],
            api_key=creds["api_key"],
            base_url=cfg.get("base_url", ""),
        )
        selected_voice = data.voice or cfg.get("default_voice", "alloy")

        try:
            audio_bytes = self.client.synthesize_speech(
                voice_config,
                text=data.text,
                voice=selected_voice,
                output_format=data.output_format,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error en TTS (proyecto %s): %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo sintetizar el audio",
                status_code=502,
                code="VOICE_TTS_FAILED",
            ) from None

        return {
            "status": "generated",
            "provider": voice_config.provider,
            "voice": selected_voice,
            "format": data.output_format,
            "size_bytes": len(audio_bytes),
        }

    def generate_subtitles(
        self,
        project_id: UUID,
        data: SubtitleRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        segments = [seg.model_dump() for seg in data.segments]
        srt = generate_srt_subtitles(segments)
        return {
            "format": "srt",
            "segments_count": len(segments),
            "content": srt,
        }

    def build_video_composition_plan(
        self,
        project_id: UUID,
        data: ComposeVideoPlanRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        try:
            image_name = validate_media_filename(data.image_filename, "image")
            audio_name = validate_media_filename(data.audio_filename, "audio")
            output_name = validate_media_filename(data.output_filename, "video")
        except ValueError as exc:
            raise NexoAIException(
                message=str(exc),
                status_code=400,
                code="INVALID_MEDIA_FILENAME",
            ) from None

        media_dir = resolve_project_media_dir(BASE_DIR, project_id)
        command = build_ffmpeg_compose_command(
            str(media_dir / image_name),
            str(media_dir / audio_name),
            str(media_dir / output_name),
            vertical=data.vertical,
        )
        return {
            "ffmpeg_available": is_ffmpeg_available(),
            "orientation": "vertical" if data.vertical else "horizontal",
            "output_path": str(media_dir / output_name),
            "command": command,
        }
