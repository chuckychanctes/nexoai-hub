from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.meta import (
    FacebookPublishRequest,
    InstagramPublishRequest,
    MetaIntegrationCreate,
    MetaIntegrationSchema,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.meta_client import MetaConfig, MetaGraphClient

META_PROVIDER = "meta_graph"


def _to_meta_schema(integration: Integration) -> MetaIntegrationSchema:
    cfg = integration.config
    return MetaIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        name=integration.name,
        page_id=cfg["page_id"],
        ig_user_id=cfg.get("ig_user_id", ""),
        api_version=cfg.get("api_version", "v21.0"),
        require_approval=bool(cfg.get("require_approval", True)),
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class MetaService:
    def __init__(self, db: Session, client: MetaGraphClient | None = None):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.client = client or MetaGraphClient()

    def configure_meta(
        self,
        project_id: UUID,
        data: MetaIntegrationCreate,
        user: User,
    ) -> MetaIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        integration = Integration(
            project_id=project_id,
            provider=META_PROVIDER,
            name=data.name,
            config={
                "page_id": data.page_id,
                "ig_user_id": data.ig_user_id,
                "api_version": data.api_version,
                "require_approval": data.require_approval,
            },
            encrypted_credentials=encrypt_credentials(
                {"access_token": data.access_token}
            ),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_meta_schema(integration)

    def list_meta_integrations(
        self,
        project_id: UUID,
        user: User,
    ) -> list[MetaIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        items = self.repository.list_by_project(
            project_id,
            provider=META_PROVIDER,
        )
        return [_to_meta_schema(item) for item in items]

    def delete_meta_integration(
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
            or integration.provider != META_PROVIDER
        ):
            raise NexoAIException(
                message="Integracion de Meta no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def _get_active_config(
        self,
        project_id: UUID,
        integration_id: UUID,
    ) -> tuple[Integration, MetaConfig]:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != META_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de Meta no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        cfg = integration.config
        meta_config = MetaConfig(
            page_id=cfg["page_id"],
            ig_user_id=cfg.get("ig_user_id", ""),
            access_token=creds["access_token"],
            api_version=cfg.get("api_version", "v21.0"),
        )
        return integration, meta_config

    def publish_facebook_post(
        self,
        project_id: UUID,
        data: FacebookPublishRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, meta_config = self._get_active_config(
            project_id,
            data.integration_id,
        )

        if integration.config.get("require_approval", True) and not data.approved:
            return {
                "status": "pending_approval",
                "platform": "facebook",
                "integration_id": str(integration.id),
                "message": data.message,
            }

        try:
            result = self.client.publish_facebook_post(
                meta_config,
                message=data.message,
                link=data.link,
                image_url=data.image_url,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error publicando en Facebook (proyecto %s): %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo publicar en Facebook",
                status_code=502,
                code="META_PUBLISH_FAILED",
            ) from None

        return {
            "status": "published",
            "platform": "facebook",
            "integration_id": str(integration.id),
            "provider_response": result,
        }

    def list_facebook_posts(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
        limit: int = 10,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        _, meta_config = self._get_active_config(project_id, integration_id)
        try:
            return self.client.list_facebook_posts(meta_config, limit=limit)
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudieron consultar publicaciones de Facebook",
                status_code=502,
                code="META_READ_FAILED",
            ) from None

    def publish_instagram_media(
        self,
        project_id: UUID,
        data: InstagramPublishRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, meta_config = self._get_active_config(
            project_id,
            data.integration_id,
        )

        if not meta_config.ig_user_id:
            raise NexoAIException(
                message="La integracion no tiene ig_user_id configurado",
                status_code=400,
                code="INSTAGRAM_ACCOUNT_NOT_CONFIGURED",
            )

        if integration.config.get("require_approval", True) and not data.approved:
            return {
                "status": "pending_approval",
                "platform": "instagram",
                "integration_id": str(integration.id),
                "image_url": data.image_url,
                "caption": data.caption,
            }

        try:
            result = self.client.publish_instagram_media(
                meta_config,
                image_url=data.image_url,
                caption=data.caption,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error publicando en Instagram (proyecto %s): %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo publicar en Instagram",
                status_code=502,
                code="META_PUBLISH_FAILED",
            ) from None

        return {
            "status": "published",
            "platform": "instagram",
            "integration_id": str(integration.id),
            "provider_response": result,
        }

    def list_instagram_media(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
        limit: int = 10,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        _, meta_config = self._get_active_config(project_id, integration_id)
        if not meta_config.ig_user_id:
            raise NexoAIException(
                message="La integracion no tiene ig_user_id configurado",
                status_code=400,
                code="INSTAGRAM_ACCOUNT_NOT_CONFIGURED",
            )
        try:
            return self.client.list_instagram_media(meta_config, limit=limit)
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudieron consultar medios de Instagram",
                status_code=502,
                code="META_READ_FAILED",
            ) from None

    def get_insights(
        self,
        project_id: UUID,
        integration_id: UUID,
        user: User,
        target: str = "facebook",
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )
        _, meta_config = self._get_active_config(project_id, integration_id)

        if target == "instagram":
            if not meta_config.ig_user_id:
                raise NexoAIException(
                    message="La integracion no tiene ig_user_id configurado",
                    status_code=400,
                    code="INSTAGRAM_ACCOUNT_NOT_CONFIGURED",
                )
            object_id = meta_config.ig_user_id
            metrics = ["impressions", "reach"]
        else:
            object_id = meta_config.page_id
            metrics = ["page_impressions", "page_post_engagements"]

        try:
            return self.client.get_insights(meta_config, object_id, metrics)
        except httpx.HTTPError:
            raise NexoAIException(
                message="No se pudieron obtener estadisticas de Meta",
                status_code=502,
                code="META_INSIGHTS_FAILED",
            ) from None
