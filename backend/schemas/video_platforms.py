from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VideoPlatformIntegrationCreate(BaseModel):
    platform: Literal["youtube", "tiktok"]
    name: str = Field(min_length=2, max_length=100)
    account_id: str = Field(min_length=2, max_length=128)
    access_token: str = Field(min_length=10, max_length=2048)
    require_approval: bool = True


class VideoPlatformIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    platform: str
    name: str
    account_id: str
    require_approval: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class YouTubePublishRequest(BaseModel):
    integration_id: UUID
    title: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=5000)
    privacy_status: Literal["private", "unlisted", "public"] = "private"
    tags: list[str] = Field(default_factory=list)
    approved: bool = False


class TikTokPublishRequest(BaseModel):
    integration_id: UUID
    title: str = Field(min_length=1, max_length=150)
    video_url: str = Field(min_length=8, max_length=1024)
    privacy_level: Literal[
        "SELF_ONLY",
        "MUTUAL_FOLLOW_FRIENDS",
        "FOLLOWER_OF_CREATOR",
        "PUBLIC_TO_EVERYONE",
    ] = "SELF_ONLY"
    approved: bool = False
