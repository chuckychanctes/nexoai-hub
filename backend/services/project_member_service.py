from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.repositories.project_member_repository import (
    ProjectMemberRepository,
)
from backend.repositories.user_repository import UserRepository
from backend.schemas.project_member import (
    ProjectMemberCreate,
    ProjectMemberSchema,
    ProjectMemberUpdate,
)
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from backend.security.roles import ProjectRole


class ProjectMemberService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ProjectMemberRepository(db)

    def check_permission(
        self,
        user: User,
        project_id: UUID,
    ) -> None:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.MANAGE_MEMBERS,
        )

    def check_role_management(
        self,
        user: User,
        project_id: UUID,
        role: ProjectRole,
    ) -> None:
        self.check_permission(
            user,
            project_id,
        )

        if role == ProjectRole.OWNER:
            raise NexoAIException(
                message="No se puede modificar la propiedad",
                status_code=403,
                code="OWNER_PROTECTED",
            )

        if user.is_superuser:
            return

        membership = self.repository.get_membership(
            user.id,
            project_id,
        )

        if membership.role == ProjectRole.ADMIN.value and role == ProjectRole.ADMIN:
            raise NexoAIException(
                message="Permisos insuficientes",
                status_code=403,
                code="PERMISSION_DENIED",
            )

    def get_member(
        self,
        project_id: UUID,
        user_id: UUID,
    ) -> ProjectMember:
        member = self.repository.get_membership(
            user_id,
            project_id,
        )

        if member is None:
            raise NexoAIException(
                message="Miembro no encontrado",
                status_code=404,
                code="MEMBER_NOT_FOUND",
            )

        return member

    def list_members(
        self,
        project_id: UUID,
        user: User,
    ) -> list[ProjectMemberSchema]:
        self.check_permission(
            user,
            project_id,
        )

        members = self.repository.list_by_project(project_id)

        return [ProjectMemberSchema.model_validate(member) for member in members]

    def add_member(
        self,
        project_id: UUID,
        data: ProjectMemberCreate,
        user: User,
    ) -> ProjectMemberSchema:
        self.check_role_management(
            user,
            project_id,
            data.role,
        )

        target = UserRepository(self.db).get_by_id(data.user_id)

        if target is None or not target.is_active:
            raise NexoAIException(
                message="Usuario no disponible",
                status_code=404,
                code="USER_NOT_FOUND",
            )

        existing = self.repository.get_membership(
            data.user_id,
            project_id,
        )

        if existing is not None:
            raise NexoAIException(
                message="El usuario ya pertenece al proyecto",
                status_code=409,
                code="MEMBER_ALREADY_EXISTS",
            )

        member = ProjectMember(
            user_id=data.user_id,
            project_id=project_id,
            role=data.role.value,
        )

        try:
            self.repository.create(member)
            self.db.commit()

        except IntegrityError:
            self.db.rollback()

            raise NexoAIException(
                message="Conflicto de membresia",
                status_code=409,
                code="MEMBERSHIP_CONFLICT",
            ) from None

        return ProjectMemberSchema.model_validate(member)

    def update_member(
        self,
        project_id: UUID,
        user_id: UUID,
        data: ProjectMemberUpdate,
        user: User,
    ) -> ProjectMemberSchema:
        self.check_permission(user, project_id)

        member = self.get_member(
            project_id,
            user_id,
        )

        self.check_role_management(
            user,
            project_id,
            ProjectRole(member.role),
        )

        self.check_role_management(
            user,
            project_id,
            data.role,
        )

        self.repository.update_role(
            member,
            data.role,
        )

        self.db.commit()

        return ProjectMemberSchema.model_validate(member)

    def remove_member(
        self,
        project_id: UUID,
        user_id: UUID,
        user: User,
    ) -> None:
        self.check_permission(user, project_id)

        member = self.get_member(
            project_id,
            user_id,
        )

        self.check_role_management(
            user,
            project_id,
            ProjectRole(member.role),
        )

        self.repository.delete(member)
        self.db.commit()
