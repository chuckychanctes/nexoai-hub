from datetime import UTC, datetime
from uuid import UUID, uuid4

from backend.core.exceptions import NexoAIException
from backend.schemas.project import (
    ProjectCreate,
    ProjectSchema,
    ProjectUpdate,
)

PROJECTS: dict[UUID, ProjectSchema] = {}


def list_projects():
    return list(PROJECTS.values())


def get_project(project_id: UUID):
    project = PROJECTS.get(project_id)

    if project is None:
        raise NexoAIException(
            message="Proyecto no encontrado",
            status_code=404,
            code="PROJECT_NOT_FOUND",
        )

    return project


def create_project(data: ProjectCreate):
    now = datetime.now(UTC)

    project = ProjectSchema(
        id=uuid4(),
        name=data.name,
        description=data.description,
        status="active",
        created_at=now,
        updated_at=now,
    )

    PROJECTS[project.id] = project

    return project


def update_project(
    project_id: UUID,
    data: ProjectUpdate,
):
    project = get_project(project_id)

    changes = data.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )

    changes["updated_at"] = datetime.now(UTC)

    updated_project = project.model_copy(
        update=changes,
    )

    PROJECTS[project_id] = updated_project

    return updated_project


def delete_project(project_id: UUID):
    get_project(project_id)

    del PROJECTS[project_id]
