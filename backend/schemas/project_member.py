from datetime import UTC, datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    field_validator,
)

from backend.security.roles import ProjectRole


class ProjectMemberCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UUID
    role: ProjectRole = ProjectRole.VIEWER


class ProjectMemberSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    project_id: UUID
    role: ProjectRole
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def normalize_datetime(
        cls,
        value: datetime,
    ) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)


class ProjectMemberUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: ProjectRole
