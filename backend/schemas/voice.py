from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

VoiceProviderName = Literal["openai_whisper", "elevenlabs"]


class VoiceIntegrationCreate(BaseModel):
    provider: VoiceProviderName
    name: str = Field(min_length=2, max_length=100)
    api_key: str = Field(min_length=8, max_length=1024)
    default_voice: str = Field(default="alloy", min_length=1, max_length=64)
    base_url: str = Field(default="", max_length=512)
    consent_confirmed: bool = False


class VoiceIntegrationSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    project_id: UUID
    provider: str
    voice_provider: str
    name: str
    default_voice: str
    base_url: str
    consent_confirmed: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


class TTSRequest(BaseModel):
    integration_id: UUID
    text: str = Field(min_length=1, max_length=5000)
    voice: str | None = Field(default=None, max_length=64)
    output_format: Literal["mp3", "wav", "ogg"] = "mp3"


class SubtitleSegment(BaseModel):
    start: float = Field(ge=0.0)
    end: float = Field(gt=0.0)
    text: str = Field(min_length=1, max_length=500)


class SubtitleRequest(BaseModel):
    segments: list[SubtitleSegment] = Field(min_length=1, max_length=500)


class ComposeVideoPlanRequest(BaseModel):
    image_filename: str = Field(min_length=3, max_length=150)
    audio_filename: str = Field(min_length=3, max_length=150)
    output_filename: str = Field(min_length=3, max_length=150)
    vertical: bool = False
