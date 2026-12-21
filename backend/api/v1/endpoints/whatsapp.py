from uuid import UUID

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import PlainTextResponse

from backend.schemas.common import APIResponse
from backend.schemas.whatsapp import (
    WhatsAppIntegrationCreate,
    WhatsAppTemplateMessageRequest,
    WhatsAppTextMessageRequest,
)
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.whatsapp_service import WhatsAppService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/whatsapp",
    tags=["Integracion WhatsApp"],
)

webhook_router = APIRouter(
    prefix="/webhooks/whatsapp",
    tags=["Webhooks WhatsApp"],
)


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_whatsapp(
    project_id: UUID,
    data: WhatsAppIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = WhatsAppService(db)
    return APIResponse(
        message="Integracion de WhatsApp configurada",
        data=service.configure_whatsapp(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_whatsapp(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = WhatsAppService(db)
    return APIResponse(
        message="Integraciones de WhatsApp",
        data=service.list_whatsapp_integrations(project_id, current_user),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_whatsapp(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = WhatsAppService(db)
    service.delete_whatsapp_integration(project_id, integration_id, current_user)
    return APIResponse(message="Integracion de WhatsApp eliminada")


@router.post(
    "/send-text",
    response_model=APIResponse,
)
def enviar_mensaje_texto(
    project_id: UUID,
    data: WhatsAppTextMessageRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = WhatsAppService(db)
    return APIResponse(
        message="Mensaje de WhatsApp enviado",
        data=service.send_text_message(project_id, data, current_user),
    )


@router.post(
    "/send-template",
    response_model=APIResponse,
)
def enviar_plantilla(
    project_id: UUID,
    data: WhatsAppTemplateMessageRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = WhatsAppService(db)
    return APIResponse(
        message="Plantilla de WhatsApp enviada",
        data=service.send_template_message(project_id, data, current_user),
    )


@webhook_router.get("/{integration_id}")
def verificar_webhook_whatsapp(
    integration_id: UUID,
    db: DatabaseSession,
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    service = WhatsAppService(db)
    challenge = service.verify_webhook_challenge(
        integration_id=integration_id,
        mode=hub_mode,
        verify_token=hub_verify_token,
        challenge=hub_challenge,
    )
    return PlainTextResponse(content=challenge)


@webhook_router.post(
    "/{integration_id}",
    response_model=APIResponse,
)
async def recibir_webhook_whatsapp(
    integration_id: UUID,
    request: Request,
    db: DatabaseSession,
    x_hub_signature_256: str | None = Header(default=None),
):
    raw_body = await request.body()
    service = WhatsAppService(db)
    return APIResponse(
        message="Evento de WhatsApp procesado",
        data=service.handle_webhook_event(
            integration_id=integration_id,
            raw_body=raw_body,
            signature_header=x_hub_signature_256,
        ),
    )
