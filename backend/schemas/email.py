from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmailIntegrationCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    smtp_host: str = Field(min_length=3, max_length=255)
    smtp_port: int = Field(default=587, ge=1, le=65535)
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255)
    sender_email: EmailStr
    use_tls: bool = True
    use_ssl: bool = False


class EmailIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    name: str
    smtp_host: str
    smtp_port: int
    username: str
    sender_email: EmailStr
    use_tls: bool
    use_ssl: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class EmailSendRequest(BaseModel):
    integration_id: UUID
    to: EmailStr
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=20000)
    is_html: bool = False


class EmailDraftRequest(BaseModel):
    subject_template: str = Field(min_length=1, max_length=200)
    body_template: str = Field(min_length=1, max_length=20000)
    variables: dict[str, str] = Field(default_factory=dict)
