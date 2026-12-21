from uuid import UUID

from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.schemas.email import (
    EmailDraftRequest,
    EmailIntegrationCreate,
    EmailSendRequest,
)
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.email_service import EmailService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/email",
    tags=["Integracion Correo"],
)


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_correo(
    project_id: UUID,
    data: EmailIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = EmailService(db)
    return APIResponse(
        message="Integracion de correo configurada",
        data=service.configure_email(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_correos(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = EmailService(db)
    return APIResponse(
        message="Integraciones de correo",
        data=service.list_email_integrations(project_id, current_user),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_correo(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = EmailService(db)
    service.delete_email_integration(project_id, integration_id, current_user)
    return APIResponse(message="Integracion de correo eliminada")


@router.post(
    "/send",
    response_model=APIResponse,
)
def enviar_correo(
    project_id: UUID,
    data: EmailSendRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = EmailService(db)
    return APIResponse(
        message="Correo enviado correctamente",
        data=service.send_email(project_id, data, current_user),
    )


@router.post(
    "/draft",
    response_model=APIResponse,
)
def generar_borrador(
    project_id: UUID,
    data: EmailDraftRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = EmailService(db)
    return APIResponse(
        message="Borrador generado",
        data=service.render_draft(project_id, data, current_user),
    )
