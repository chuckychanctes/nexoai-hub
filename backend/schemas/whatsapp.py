from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WhatsAppIntegrationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    phone_number_id: str = Field(min_length=3, max_length=64)
    waba_id: str = Field(default="", max_length=64)
    access_token: str = Field(min_length=10, max_length=1024)
    verify_token: str = Field(min_length=8, max_length=255)
    app_secret: str = Field(default="", max_length=255)
    api_version: str = Field(default="v21.0", min_length=2, max_length=16)


class WhatsAppIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    name: str
    phone_number_id: str
    waba_id: str
    api_version: str
    has_app_secret: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class WhatsAppTextMessageRequest(BaseModel):
    integration_id: UUID
    to: str = Field(min_length=7, max_length=20)
    text: str = Field(min_length=1, max_length=4096)
    preview_url: bool = False


class WhatsAppTemplateMessageRequest(BaseModel):
    integration_id: UUID
    to: str = Field(min_length=7, max_length=20)
    template_name: str = Field(min_length=1, max_length=128)
    language_code: str = Field(default="es", min_length=2, max_length=16)
    components: list[dict] = Field(default_factory=list)
