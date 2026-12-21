from uuid import UUID

from fastapi import APIRouter, Response

from backend.core.exceptions import NexoAIException
from backend.repositories.project_repository import (
    ProjectRepository,
)
from backend.schemas.common import APIResponse
from backend.schemas.project import ProjectSchema
from backend.security.dependencies import DatabaseSession
from backend.security.machine_dependencies import (
    ProjectReadAPIKey,
)

router = APIRouter(
    prefix="/machine",
    tags=["Aplicaciones externas"],
)


@router.get(
    "/projects/{project_id}",
    response_model=APIResponse,
)
def obtener_proyecto_externo(
    project_id: UUID,
    response: Response,
    db: DatabaseSession,
    api_key: ProjectReadAPIKey,
):
    response.headers["Cache-Control"] = "no-store"

    repository = ProjectRepository(db)

    project = repository.get_by_id(api_key.project_id)

    if project is None or project.status != "active":
        raise NexoAIException(
            message="Proyecto no encontrado",
            status_code=404,
            code="PROJECT_NOT_FOUND",
        )

    return APIResponse(
        message="Proyecto encontrado",
        data=ProjectSchema.model_validate(project),
    )
