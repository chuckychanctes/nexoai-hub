from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.video_platforms import (
    TikTokPublishRequest,
    VideoPlatformIntegrationCreate,
    VideoPlatformIntegrationSchema,
    YouTubePublishRequest,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.tiktok.client import TikTokClient, TikTokConfig
from integrations.youtube.client import YouTubeClient, YouTubeConfig

YOUTUBE_PROVIDER = "youtube_data"
TIKTOK_PROVIDER = "tiktok_open"

PLATFORM_TO_PROVIDER = {
    "youtube": YOUTUBE_PROVIDER,
    "tiktok": TIKTOK_PROVIDER,
}


def _to_video_schema(integration: Integration) -> VideoPlatformIntegrationSchema:
    cfg = integration.config
    return VideoPlatformIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        platform=cfg["platform"],
        name=integration.name,
        account_id=cfg["account_id"],
        require_approval=bool(cfg.get("require_approval", True)),
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class VideoPlatformsService:
    def __init__(
        self,
        db: Session,
        youtube_client: YouTubeClient | None = None,
        tiktok_client: TikTokClient | None = None,
    ):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.youtube_client = youtube_client or YouTubeClient()
        self.tiktok_client = tiktok_client or TikTokClient()

    def configure_integration(
        self,
        project_id: UUID,
        data: VideoPlatformIntegrationCreate,
        user: User,
    ) -> VideoPlatformIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        provider = PLATFORM_TO_PROVIDER[data.platform]
        integration = Integration(
            project_id=project_id,
            provider=provider,
            name=data.name,
            config={
                "platform": data.platform,
                "account_id": data.account_id,
                "require_approval": data.require_approval,
            },
            encrypted_credentials=encrypt_credentials(
                {"access_token": data.access_token}
            ),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_video_schema(integration)

    def list_integrations(
        self,
        project_id: UUID,
        user: User,
        platform: str | None = None,
    ) -> list[VideoPlatformIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        if platform is not None:
            items = self.repository.list_by_project(
                project_id,
                provider=PLATFORM_TO_PROVIDER[platform],
            )
        else:
            items = self.repository.list_by_project(
                project_id,
                provider=YOUTUBE_PROVIDER,
            ) + self.repository.list_by_project(
                project_id,
                provider=TIKTOK_PROVIDER,
            )
        return [_to_video_schema(item) for item in items]

    def delete_integration(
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
            or integration.provider not in PLATFORM_TO_PROVIDER.values()
        ):
            raise NexoAIException(
                message="Integracion de video no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def _get_active_integration(
        self,
        project_id: UUID,
        integration_id: UUID,
        expected_provider: str,
    ) -> tuple[Integration, str]:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != expected_provider
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de video no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        return integration, creds["access_token"]

    def publish_youtube_video(
        self,
        project_id: UUID,
        data: YouTubePublishRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, access_token = self._get_active_integration(
            project_id,
            data.integration_id,
            YOUTUBE_PROVIDER,
        )

        if integration.config.get("require_approval", True) and not data.approved:
            return {
                "status": "pending_approval",
                "platform": "youtube",
                "integration_id": str(integration.id),
                "title": data.title,
            }

        yt_config = YouTubeConfig(
            channel_id=integration.config["account_id"],
            access_token=access_token,
        )

        try:
            result = self.youtube_client.create_video_upload_session(
                yt_config,
                title=data.title,
                description=data.description,
                privacy_status=data.privacy_status,
                tags=data.tags,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error publicando en YouTube (proyecto %s): %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo iniciar la publicacion en YouTube",
                status_code=502,
                code="YOUTUBE_PUBLISH_FAILED",
            ) from None

        return {
            "status": "published",
            "platform": "youtube",
            "integration_id": str(integration.id),
            "provider_response": result,
        }

    def get_youtube_channel_and_videos(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
        max_results: int = 10,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        integration, access_token = self._get_active_integration(
            project_id,
            integration_id,
            YOUTUBE_PROVIDER,
        )
        yt_config = YouTubeConfig(
            channel_id=integration.config["account_id"],
            access_token=access_token,
        )
        try:
            channel = self.youtube_client.get_channel_info(yt_config)
            videos = self.youtube_client.list_videos(yt_config, max_results=max_results)
            return {"channel": channel, "videos": videos}
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudo consultar el canal de YouTube",
                status_code=502,
                code="YOUTUBE_READ_FAILED",
            ) from None

    def get_youtube_video_stats(
        self,
        project_id: UUID,
        integration_id: UUID,
        video_id: str,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        integration, access_token = self._get_active_integration(
            project_id,
            integration_id,
            YOUTUBE_PROVIDER,
        )
        yt_config = YouTubeConfig(
            channel_id=integration.config["account_id"],
            access_token=access_token,
        )
        try:
            return self.youtube_client.get_video_statistics(yt_config, video_id)
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudieron obtener estadisticas de YouTube",
                status_code=502,
                code="YOUTUBE_READ_FAILED",
            ) from None

    def publish_tiktok_video(
        self,
        project_id: UUID,
        data: TikTokPublishRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, access_token = self._get_active_integration(
            project_id,
            data.integration_id,
            TIKTOK_PROVIDER,
        )

        if integration.config.get("require_approval", True) and not data.approved:
            return {
                "status": "pending_approval",
                "platform": "tiktok",
                "integration_id": str(integration.id),
                "title": data.title,
            }

        tt_config = TikTokConfig(
            open_id=integration.config["account_id"],
            access_token=access_token,
        )

        try:
            result = self.tiktok_client.init_video_publish(
                tt_config,
                title=data.title,
                video_url=data.video_url,
                privacy_level=data.privacy_level,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error publicando en TikTok (proyecto %s): %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo iniciar la publicacion en TikTok",
                status_code=502,
                code="TIKTOK_PUBLISH_FAILED",
            ) from None

        return {
            "status": "published",
            "platform": "tiktok",
            "integration_id": str(integration.id),
            "provider_response": result,
        }

    def get_tiktok_publish_status(
        self,
        project_id: UUID,
        integration_id: UUID,
        publish_id: str,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        integration, access_token = self._get_active_integration(
            project_id,
            integration_id,
            TIKTOK_PROVIDER,
        )
        tt_config = TikTokConfig(
            open_id=integration.config["account_id"],
            access_token=access_token,
        )
        try:
            return self.tiktok_client.get_publish_status(tt_config, publish_id)
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudo consultar el estado de publicacion en TikTok",
                status_code=502,
                code="TIKTOK_READ_FAILED",
            ) from None
