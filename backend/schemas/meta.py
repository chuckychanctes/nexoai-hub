from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MetaIntegrationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    page_id: str = Field(min_length=3, max_length=64)
    ig_user_id: str = Field(default="", max_length=64)
    access_token: str = Field(min_length=10, max_length=1024)
    api_version: str = Field(default="v21.0", min_length=2, max_length=16)
    require_approval: bool = True


class MetaIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    name: str
    page_id: str
    ig_user_id: str
    api_version: str
    require_approval: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class FacebookPublishRequest(BaseModel):
    integration_id: UUID
    message: str = Field(min_length=1, max_length=5000)
    link: str | None = Field(default=None, max_length=1024)
    image_url: str | None = Field(default=None, max_length=1024)
    approved: bool = False


class InstagramPublishRequest(BaseModel):
    integration_id: UUID
    image_url: str = Field(min_length=8, max_length=1024)
    caption: str = Field(default="", max_length=2200)
    approved: bool = False
