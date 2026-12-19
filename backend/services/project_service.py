from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from backend.core.exceptions import NexoAIException
from backend.models.project import Project
from backend.repositories.project_repository import (
    ProjectRepository,
)
from backend.schemas.project import (
    ProjectCreate,
    ProjectSchema,
    ProjectUpdate,
)


class ProjectService:
    def __init__(self, db: Session):
        self.db = db
        self.repository = ProjectRepository(db)

    def list_projects(self):
        projects = self.repository.list_all()

        return [ProjectSchema.model_validate(project) for project in projects]

    def get_project(self, project_id: UUID):
        project = self.repository.get_by_id(project_id)

        if project is None:
            raise NexoAIException(
                message="Proyecto no encontrado",
                status_code=404,
                code="PROJECT_NOT_FOUND",
            )

        return project

    def create_project(self, data: ProjectCreate):
        project = Project(
            name=data.name,
            description=data.description,
            status="active",
        )

        project = self.repository.create(project)

        self.db.commit()

        return ProjectSchema.model_validate(project)

    def update_project(
        self,
        project_id: UUID,
        data: ProjectUpdate,
    ):
        project = self.get_project(project_id)

        changes = data.model_dump(
            exclude_unset=True,
            exclude_none=True,
        )

        changes["updated_at"] = datetime.now(UTC)

        project = self.repository.update(
            project,
            changes,
        )

        self.db.commit()

        return ProjectSchema.model_validate(project)

    def delete_project(self, project_id: UUID):
        project = self.get_project(project_id)

        self.repository.delete(project)

        self.db.commit()
