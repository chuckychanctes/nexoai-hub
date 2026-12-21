import smtplib
from uuid import UUID

from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.core.logging import logger
from backend.models.integration import Integration
from backend.models.user import User
from backend.repositories.integration_repository import IntegrationRepository
from backend.schemas.email import (
    EmailDraftRequest,
    EmailIntegrationCreate,
    EmailIntegrationSchema,
    EmailSendRequest,
)
from backend.security.encryption import decrypt_credentials, encrypt_credentials
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from integrations.email.client import (
    EmailClient,
    EmailMessagePayload,
    SMTPConfig,
    render_email_template,
)

EMAIL_PROVIDER = "email_smtp"


def _to_email_schema(integration: Integration) -> EmailIntegrationSchema:
    cfg = integration.config
    return EmailIntegrationSchema(
        id=integration.id,
        project_id=integration.project_id,
        provider=integration.provider,
        name=integration.name,
        smtp_host=cfg["smtp_host"],
        smtp_port=cfg["smtp_port"],
        username=cfg["username"],
        sender_email=cfg["sender_email"],
        use_tls=cfg["use_tls"],
        use_ssl=cfg["use_ssl"],
        is_active=integration.is_active,
        created_at=integration.created_at,
        updated_at=integration.updated_at,
    )


class EmailService:
    def __init__(self, db: Session, client: EmailClient | None = None):
        self.db = db
        self.repository = IntegrationRepository(db)
        self.client = client or EmailClient()

    def configure_email(
        self,
        project_id: UUID,
        data: EmailIntegrationCreate,
        user: User,
    ) -> EmailIntegrationSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_INTEGRATIONS,
        )

        integration = Integration(
            project_id=project_id,
            provider=EMAIL_PROVIDER,
            name=data.name,
            config={
                "smtp_host": data.smtp_host,
                "smtp_port": data.smtp_port,
                "username": data.username,
                "sender_email": str(data.sender_email),
                "use_tls": data.use_tls,
                "use_ssl": data.use_ssl,
            },
            encrypted_credentials=encrypt_credentials({"password": data.password}),
            is_active=True,
        )

        self.repository.create(integration)
        self.db.commit()
        return _to_email_schema(integration)

    def list_email_integrations(
        self,
        project_id: UUID,
        user: User,
    ) -> list[EmailIntegrationSchema]:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        integrations = self.repository.list_by_project(
            project_id,
            provider=EMAIL_PROVIDER,
        )
        return [_to_email_schema(item) for item in integrations]

    def delete_email_integration(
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
            or integration.provider != EMAIL_PROVIDER
        ):
            raise NexoAIException(
                message="Integracion de correo no encontrada",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        self.repository.delete(integration)
        self.db.commit()

    def send_email(
        self,
        project_id: UUID,
        data: EmailSendRequest,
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
            or integration.provider != EMAIL_PROVIDER
            or not integration.is_active
        ):
            raise NexoAIException(
                message="Integracion de correo no disponible",
                status_code=404,
                code="INTEGRATION_NOT_FOUND",
            )

        creds = decrypt_credentials(integration.encrypted_credentials)
        cfg = integration.config
        smtp_config = SMTPConfig(
            host=cfg["smtp_host"],
            port=cfg["smtp_port"],
            username=cfg["username"],
            password=creds["password"],
            sender_email=cfg["sender_email"],
            use_tls=cfg["use_tls"],
            use_ssl=cfg["use_ssl"],
        )
        payload = EmailMessagePayload(
            to=str(data.to),
            subject=data.subject,
            body=data.body,
            is_html=data.is_html,
        )

        try:
            self.client.send_email(smtp_config, payload)
        except (smtplib.SMTPException, OSError) as exc:
            logger.error(
                "Error enviando correo en proyecto %s: %s",
                project_id,
                type(exc).__name__,
            )
            raise NexoAIException(
                message="No se pudo enviar el correo",
                status_code=502,
                code="EMAIL_SEND_FAILED",
            ) from None

        logger.info(
            "Correo enviado en proyecto %s mediante integracion %s",
            project_id,
            integration.id,
        )
        return {
            "status": "sent",
            "integration_id": str(integration.id),
            "to": str(data.to),
            "subject": data.subject,
        }

    def render_draft(
        self,
        project_id: UUID,
        data: EmailDraftRequest,
        user: User,
    ) -> dict:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.EXECUTE_AUTOMATIONS,
        )

        return {
            "status": "draft",
            "subject": render_email_template(data.subject_template, data.variables),
            "body": render_email_template(data.body_template, data.variables),
        }
