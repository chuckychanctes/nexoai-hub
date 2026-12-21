from enum import StrEnum
from uuid import UUID

from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.models.user import User
from backend.repositories.project_member_repository import (
    ProjectMemberRepository,
)
from backend.repositories.project_repository import (
    ProjectRepository,
)
from backend.security.roles import ProjectRole


class ProjectPermission(StrEnum):
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    MANAGE_MEMBERS = "manage_members"
    MANAGE_INTEGRATIONS = "manage_integrations"
    EXECUTE_AUTOMATIONS = "execute_automations"
    MANAGE_API_KEYS = "manage_api_keys"


ROLE_PERMISSIONS = {
    ProjectRole.OWNER: set(ProjectPermission),
    ProjectRole.ADMIN: {
        ProjectPermission.READ,
        ProjectPermission.UPDATE,
        ProjectPermission.MANAGE_MEMBERS,
        ProjectPermission.MANAGE_INTEGRATIONS,
        ProjectPermission.EXECUTE_AUTOMATIONS,
    },
    ProjectRole.OPERATOR: {
        ProjectPermission.READ,
        ProjectPermission.EXECUTE_AUTOMATIONS,
    },
    ProjectRole.VIEWER: {
        ProjectPermission.READ,
    },
}


def require_project_permission(
    db: Session,
    user: User,
    project_id: UUID,
    permission: ProjectPermission,
) -> None:
    if not user.is_active:
        raise NexoAIException(
            message="Usuario desactivado",
            status_code=403,
            code="USER_INACTIVE",
        )

    project_repository = ProjectRepository(db)

    project = project_repository.get_by_id(project_id)

    if project is None:
        raise NexoAIException(
            message="Proyecto no encontrado",
            status_code=404,
            code="PROJECT_NOT_FOUND",
        )

    if user.is_superuser:
        return

    repository = ProjectMemberRepository(db)

    membership = repository.get_membership(
        user.id,
        project_id,
    )

    if membership is None:
        raise NexoAIException(
            message="Proyecto no encontrado",
            status_code=404,
            code="PROJECT_NOT_FOUND",
        )

    try:
        role = ProjectRole(membership.role)

    except (ValueError, TypeError):
        raise NexoAIException(
            message="Permisos insuficientes",
            status_code=403,
            code="PERMISSION_DENIED",
        ) from None

    permissions = ROLE_PERMISSIONS.get(
        role,
        set(),
    )

    if permission not in permissions:
        raise NexoAIException(
            message="Permisos insuficientes",
            status_code=403,
            code="PERMISSION_DENIED",
        )