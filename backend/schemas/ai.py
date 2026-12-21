from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

AIProviderName = Literal["openai", "anthropic", "gemini", "ollama"]


class AIIntegrationCreate(BaseModel):
    provider: AIProviderName
    name: str = Field(min_length=2, max_length=100)
    model: str = Field(min_length=2, max_length=120)
    api_key: str = Field(default="", max_length=1024)
    base_url: str = Field(default="", max_length=512)
    max_tokens_limit: int = Field(default=2048, ge=64, le=8192)


class AIIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    ai_provider: str
    name: str
    model: str
    base_url: str
    max_tokens_limit: int
    has_api_key: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AIGenerateRequest(BaseModel):
    integration_id: UUID
    prompt: str = Field(min_length=1, max_length=12000)
    system_prompt: str = Field(default="", max_length=4000)
    agent_role: str | None = Field(default=None, max_length=50)
    temperature: float = Field(default=0.4, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=16, le=8192)
    fallback_integration_id: UUID | None = None
