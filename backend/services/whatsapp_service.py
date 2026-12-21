import hmac
import json
from uuid import UUID

import httpx
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.whatsapp import (
    WhatsAppIntegrationCreate,
    WhatsAppIntegrationSchema,
    WhatsAppTemplateMessageRequest,
    WhatsAppTextMessageRequest,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.whatsapp.client import (
    WhatsAppClient,
    WhatsAppConfig,
    parse_incoming_messages,
    verify_webhook_signature,
)

WHATSAPP_PROVIDER = "whatsapp_cloud"


def _to_whatsapp_schema(integration: Integration) -> WhatsAppIntegrationSchema:
    cfg = integration.config
    return WhatsAppIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        name=integration.name,
        phone_number_id=cfg["phone_number_id"],
        waba_id=cfg.get("waba_id", ""),
        api_version=cfg.get("api_version", "v21.0"),
        has_app_secret=bool(cfg.get("has_app_secret", False)),
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class WhatsAppService:
    def __init__(self, db: Session, client: WhatsAppClient | None = None):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.client = client or WhatsAppClient()

    def configure_whatsapp(
        self,
        project_id: UUID,
        data: WhatsAppIntegrationCreate,
        user: User,
    ) -> WhatsAppIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        integration = Integration(
            project_id=project_id,
            provider=WHATSAPP_PROVIDER,
            name=data.name,
            config={
                "phone_number_id": data.phone_number_id,
                "waba_id": data.waba_id,
                "api_version": data.api_version,
                "has_app_secret": bool(data.app_secret),
            },
            encrypted_credentials=encrypt_credentials(
                {
                    "access_token": data.access_token,
                    "verify_token": data.verify_token,
                    "app_secret": data.app_secret,
                }
            ),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_whatsapp_schema(integration)

    def list_whatsapp_integrations(
        self,
        project_id: UUID,
        user: User,
    ) -> list[WhatsAppIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        items = self.repository.list_by_project(
            project_id,
            provider=WHATSAPP_PROVIDER,
        )
        return [_to_whatsapp_schema(item) for item in items]

    def delete_whatsapp_integration(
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
            or integration.provider != WHATSAPP_PROVIDER
        ):
            raise NexoAIException(
                message="Integracion de WhatsApp no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def _get_active_integration(
        self,
        project_id: UUID,
        integration_id: UUID,
    ) -> tuple[Integration, WhatsAppConfig]:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.project_id != project_id
            or integration.provider != WHATSAPP_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de WhatsApp no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        cfg = integration.config
        wa_config = WhatsAppConfig(
            phone_number_id=cfg["phone_number_id"],
            access_token=creds["access_token"],
            api_version=cfg.get("api_version", "v21.0"),
        )
        return integration, wa_config

    def send_text_message(
        self,
        project_id: UUID,
        data: WhatsAppTextMessageRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, wa_config = self._get_active_integration(
            project_id,
            data.integration_id,
        )

        try:
            api_response = self.client.send_text_message(
                wa_config,
                to=data.to,
                text=data.text,
                preview_url=data.preview_url,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error enviando mensaje WhatsApp en proyecto %s: %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo enviar el mensaje de WhatsApp",
                status_code=502,
                code="WHATSAPP_SEND_FAILED",
            ) from None

        return {
            "status": "sent",
            "integration_id": str(integration.id),
            "to": data.to,
            "provider_response": api_response,
        }

    def send_template_message(
        self,
        project_id: UUID,
        data: WhatsAppTemplateMessageRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        integration, wa_config = self._get_active_integration(
            project_id,
            data.integration_id,
        )

        try:
            api_response = self.client.send_template_message(
                wa_config,
                to=data.to,
                template_name=data.template_name,
                language_code=data.language_code,
                components=data.components or None,
            )
        except httpx.HTTPError as exc:
            logger.error(
                "Error enviando plantilla WhatsApp en proyecto %s: %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo enviar la plantilla de WhatsApp",
                status_code=502,
                code="WHATSAPP_SEND_FAILED",
            ) from None

        return {
            "status": "sent",
            "integration_id": str(integration.id),
            "to": data.to,
            "template_name": data.template_name,
            "provider_response": api_response,
        }

    def verify_webhook_challenge(
        self,
        integration_id: UUID,
        mode: str | None,
        verify_token: str | None,
        challenge: str | None,
    ) -> str:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.provider != WHATSAPP_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de WhatsApp no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        expected_token = creds.get("verify_token", "")
        if (
            mode != "subscribe"
            or not verify_token
            or not challenge
            or not hmac.compare_digest(verify_token, expected_token)
        ):
            raise NexoAIException(
                message="Token de verificacion invalido",
                status_code=403,
                code="INVALID_WEBHOOK_TOKEN",
            )

        return challenge

    def handle_webhook_event(
        self,
        integration_id: UUID,
        raw_body: bytes,
        signature_header: str | None,
    ) -> dict:
        integration = self.repository.get_by_id(integration_id)
        if (
            integration is None
            or integration.provider != WHATSAPP_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de WhatsApp no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        app_secret = creds.get("app_secret", "")
        if app_secret and not verify_webhook_signature(
            raw_body,
            signature_header,
            app_secret,
        ):
            raise NexoAIException(
                message="Firma de webhook invalida",
                status_code=403,
                code="INVALID_WEBHOOK_SIGNATURE",
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise NexoAIException(
                message="Payload de webhook invalido",
                status_code=400,
                code="INVALID_WEBHOOK_PAYLOAD",
            ) from None

        messages = parse_incoming_messages(payload)
        logger.info(
            "Webhook WhatsApp recibido en integracion %s (%s mensajes)",
            integration.id,
            len(messages),
        )
        return {
            "received_messages": len(messages),
            "messages": messages,
        }
