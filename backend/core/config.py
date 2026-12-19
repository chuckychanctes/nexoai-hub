from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "NexoAI Hub"
    app_version: str = "0.3.0"
    app_env: str = "development"

    app_host: str = "127.0.0.1"
    app_port: int = 8000

    debug: bool = False

    api_prefix: str = "/api/v1"

    log_level: str = "INFO"

    database_url: str = "sqlite:///./data/nexoai.db"
    database_echo: bool = False

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        value = value.strip()

        if not value.startswith("/"):
            raise ValueError("API_PREFIX debe comenzar con '/'.")

        if value.endswith("/"):
            raise ValueError("API_PREFIX no debe terminar con '/'.")

        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
