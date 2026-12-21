from uuid import UUID

from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.schemas.project import (
    ProjectCreate,
    ProjectSchema,
    ProjectUpdate,
)
from backend.security.dependencies import (
    CurrentUser,
    DatabaseSession,
)
from backend.services.project_service import ProjectService

router = APIRouter(
    prefix="/projects",
    tags=["Proyectos"],
)


@router.get("", response_model=APIResponse)
def listar_proyectos(
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectService(db)

    return APIResponse(
        message="Listado de proyectos",
        data=service.list_projects(current_user),
    )


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def crear_proyecto(
    data: ProjectCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectService(db)

    return APIResponse(
        message="Proyecto creado correctamente",
        data=service.create_project(
            data,
            current_user,
        ),
    )


@router.get(
    "/{project_id}",
    response_model=APIResponse,
)
def obtener_proyecto(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectService(db)

    project = service.get_project(
        project_id,
        current_user,
    )

    return APIResponse(
        message="Proyecto encontrado",
        data=ProjectSchema.model_validate(project),
    )


@router.patch(
    "/{project_id}",
    response_model=APIResponse,
)
def actualizar_proyecto(
    project_id: UUID,
    data: ProjectUpdate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectService(db)

    return APIResponse(
        message="Proyecto actualizado correctamente",
        data=service.update_project(
            project_id,
            data,
            current_user,
        ),
    )


@router.delete(
    "/{project_id}",
    response_model=APIResponse,
)
def eliminar_proyecto(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectService(db)

    service.delete_project(
        project_id,
        current_user,
    )

    return APIResponse(
        message="Proyecto eliminado correctamente",
    )
