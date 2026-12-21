from datetime import UTC, datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from backend.security.scopes import APIKeyScope


class APIKeyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=3, max_length=100)

    scopes: list[APIKeyScope] = Field(
        min_length=1,
        max_length=4,
    )

    expires_in_days: int = Field(
        default=30,
        ge=1,
        le=365,
    )

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("scopes")
    @classmethod
    def validate_scopes(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Los scopes no pueden repetirse.")
        return value


class APIKeySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    key_id: str
    project_id: UUID
    created_by: UUID
    scopes: list[APIKeyScope]
    is_active: bool
    created_at: datetime
    expires_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None

    @field_validator(
        "created_at",
        "expires_at",
        "last_used_at",
        "revoked_at",
    )
    @classmethod
    def normalize_datetime(cls, value):
        if value is None:
            return None

        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)

        return value.astimezone(UTC)


class APIKeyCreated(APIKeySchema):
    api_key: str = Field(repr=False)
