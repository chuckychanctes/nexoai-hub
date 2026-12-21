from uuid import UUID

from fastapi import APIRouter

from backend.schemas.ai import AIGenerateRequest, AIIntegrationCreate
from backend.schemas.common import APIResponse
from backend.security.dependencies import CurrentUser, DatabaseSession
from backend.services.ai_service import AIService

router = APIRouter(
    prefix="/projects/{project_id}/integrations/ai",
    tags=["Inteligencia Artificial y Agentes"],
)


@router.get(
    "/agents",
    response_model=APIResponse,
)
def listar_agentes(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = AIService(db)
    return APIResponse(
        message="Agentes disponibles",
        data=service.list_available_agents(),
    )


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def configurar_ia(
    project_id: UUID,
    data: AIIntegrationCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = AIService(db)
    return APIResponse(
        message="Proveedor de IA configurado",
        data=service.configure_ai(project_id, data, current_user),
    )


@router.get(
    "",
    response_model=APIResponse,
)
def listar_proveedores_ia(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = AIService(db)
    return APIResponse(
        message="Proveedores de IA configurados",
        data=service.list_ai_integrations(project_id, current_user),
    )


@router.delete(
    "/{integration_id}",
    response_model=APIResponse,
)
def eliminar_proveedor_ia(
    project_id: UUID,
    integration_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = AIService(db)
    service.delete_ai_integration(project_id, integration_id, current_user)
    return APIResponse(message="Proveedor de IA eliminado")


@router.post(
    "/generate",
    response_model=APIResponse,
)
def generar_con_ia(
    project_id: UUID,
    data: AIGenerateRequest,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = AIService(db)
    return APIResponse(
        message="Respuesta generada correctamente",
        data=service.generate(project_id, data, current_user),
    )
