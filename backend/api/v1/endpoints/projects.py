from uuid import UUID

from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
)
from backend.services.project_service import (
    create_project,
    delete_project,
    get_project,
    list_projects,
    update_project,
)

router = APIRouter(
    prefix="/projects",
    tags=["Proyectos"],
)


@router.get("", response_model=APIResponse)
def listar_proyectos():
    return APIResponse(
        message="Listado de proyectos",
        data=list_projects(),
    )


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def crear_proyecto(data: ProjectCreate):
    return APIResponse(
        message="Proyecto creado correctamente",
        data=create_project(data),
    )


@router.get(
    "/{project_id}",
    response_model=APIResponse,
)
def obtener_proyecto(project_id: UUID):
    return APIResponse(
        message="Proyecto encontrado",
        data=get_project(project_id),
    )


@router.patch(
    "/{project_id}",
    response_model=APIResponse,
)
def actualizar_proyecto(
    project_id: UUID,
    data: ProjectUpdate,
):
    return APIResponse(
        message="Proyecto actualizado correctamente",
        data=update_project(project_id, data),
    )


@router.delete(
    "/{project_id}",
    response_model=APIResponse,
)
def eliminar_proyecto(project_id: UUID):
    delete_project(project_id)

    return APIResponse(
        message="Proyecto eliminado correctamente",
    )
