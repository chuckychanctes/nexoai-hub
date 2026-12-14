from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)

    description: str = Field(
        default="",
        max_length=500,
    )


class ProjectUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    status: Literal["active", "inactive"] | None = None


class ProjectSchema(BaseModel):
    id: UUID
    name: str
    description: str
    status: Literal["active", "inactive"]
    created_at: datetime
    updated_at: datetime
