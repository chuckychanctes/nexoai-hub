from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.project import Project


class ProjectRepository:
    def __init__(self, db: Session):
        self.db = db

    def list_all(self):
        statement = select(Project).order_by(
            Project.created_at.desc(),
            Project.id,
        )

        return list(self.db.scalars(statement).all())

    def get_by_id(self, project_id: UUID):
        return self.db.get(
            Project,
            project_id,
        )

    def create(self, project: Project):
        self.db.add(project)
        self.db.flush()
        self.db.refresh(project)

        return project

    def update(self, project: Project, changes: dict):
        for field, value in changes.items():
            setattr(project, field, value)

        self.db.flush()
        self.db.refresh(project)

        return project

    def delete(self, project: Project):
        self.db.delete(project)
        self.db.flush()
