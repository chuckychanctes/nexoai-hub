from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models.project_member import ProjectMember
from backend.security.roles import ProjectRole


class ProjectMemberRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_membership(
        self,
        user_id: UUID,
        project_id: UUID,
    ) -> ProjectMember | None:
        statement = select(ProjectMember).where(
            ProjectMember.user_id == user_id,
            ProjectMember.project_id == project_id,
        )

        return self.db.scalar(statement)

    def list_by_project(
        self,
        project_id: UUID,
    ) -> list[ProjectMember]:
        statement = select(ProjectMember).where(ProjectMember.project_id == project_id)

        return list(self.db.scalars(statement).all())

    def list_by_user(
        self,
        user_id: UUID,
    ) -> list[ProjectMember]:
        statement = select(ProjectMember).where(ProjectMember.user_id == user_id)

        return list(self.db.scalars(statement).all())

    def create(
        self,
        member: ProjectMember,
    ) -> ProjectMember:
        self.db.add(member)
        self.db.flush()
        self.db.refresh(member)

        return member

    def update_role(
        self,
        member: ProjectMember,
        role: ProjectRole,
    ) -> ProjectMember:
        member.role = role.value

        self.db.flush()
        self.db.refresh(member)

        return member

    def delete(
        self,
        member: ProjectMember,
    ) -> None:
        self.db.delete(member)
        self.db.flush()
