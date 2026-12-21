from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from backend.models.project import Project
from backend.models.project_member import ProjectMember
from backend.models.user import User
from backend.repositories.project_member_repository import (
    ProjectMemberRepository,
)
from backend.repositories.project_repository import (
    ProjectRepository,
)
from backend.schemas.project import (
    ProjectCreate,
    ProjectSchema,
    ProjectUpdate,
)
from backend.security.permissions import (
    ProjectPermission,
    require_project_permission,
)
from backend.security.roles import ProjectRole


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ProjectRepository(db)

    def list_projects(
        self,
        user: User,
    ) -> list[ProjectSchema]:
        if user.is_superuser:
            projects = self.repository.list_all()
        else:
            projects = self.repository.list_by_user(user.id)

        return [ProjectSchema.model_validate(project) for project in projects]

    def get_project(
        self,
        project_id: UUID,
        user: User,
    ) -> Project:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.READ,
        )

        return self.repository.get_by_id(project_id)

    def create_project(
        self,
        data: ProjectCreate,
        user: User,
    ) -> ProjectSchema:
        project = Project(
            name=data.name,
            description=data.description,
            status="active",
        )

        self.repository.create(project)

        membership_repository = ProjectMemberRepository(self.db)

        membership_repository.create(
            ProjectMember(
                user_id=user.id,
                project_id=project.id,
                role=ProjectRole.OWNER.value,
            )
        )

        self.db.commit()

        return ProjectSchema.model_validate(project)

    def update_project(
        self,
        project_id: UUID,
        data: ProjectUpdate,
        user: User,
    ) -> ProjectSchema:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.UPDATE,
        )

        project = self.repository.get_by_id(project_id)

        changes = data.model_dump(
            exclude_unset=True,
            exclude_none=True,
        )

        changes["updated_at"] = datetime.now(UTC)

        self.repository.update(
            project,
            changes,
        )

        self.db.commit()

        return ProjectSchema.model_validate(project)

    def delete_project(
        self,
        project_id: UUID,
        user: User,
    ) -> None:
        require_project_permission(
            self.db,
            user,
            project_id,
            ProjectPermission.DELETE,
        )

        project = self.repository.get_by_id(project_id)

        self.repository.delete(project)

        self.db.commit()
