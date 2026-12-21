from uuid import UUID

from fastapi import APIRouter

from backend.schemas.common import APIResponse
from backend.schemas.project_member import (
    ProjectMemberCreate,
    ProjectMemberUpdate,
)
from backend.security.dependencies import (
    CurrentUser,
    DatabaseSession,
)
from backend.services.project_member_service import (
    ProjectMemberService,
)

router = APIRouter(
    prefix="/projects/{project_id}/members",
    tags=["Miembros de proyectos"],
)


@router.get("", response_model=APIResponse)
def listar_miembros(
    project_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectMemberService(db)

    return APIResponse(
        message="Listado de miembros",
        data=service.list_members(
            project_id,
            current_user,
        ),
    )


@router.post(
    "",
    response_model=APIResponse,
    status_code=201,
)
def agregar_miembro(
    project_id: UUID,
    data: ProjectMemberCreate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectMemberService(db)

    return APIResponse(
        message="Miembro agregado",
        data=service.add_member(
            project_id,
            data,
            current_user,
        ),
    )


@router.patch(
    "/{user_id}",
    response_model=APIResponse,
)
def actualizar_miembro(
    project_id: UUID,
    user_id: UUID,
    data: ProjectMemberUpdate,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectMemberService(db)

    return APIResponse(
        message="Rol actualizado",
        data=service.update_member(
            project_id,
            user_id,
            data,
            current_user,
        ),
    )


@router.delete(
    "/{user_id}",
    response_model=APIResponse,
)
def eliminar_miembro(
    project_id: UUID,
    user_id: UUID,
    db: DatabaseSession,
    current_user: CurrentUser,
):
    service = ProjectMemberService(db)

    service.remove_member(
        project_id,
        user_id,
        current_user,
    )

    return APIResponse(
        message="Miembro eliminado",
    )
