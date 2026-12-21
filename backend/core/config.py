from functools import lru_cache
from pathlib import Path
from typing import Literal, Self

from pydantic import (
    Field,
    SecretStr,
    field_validator,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Application
    app_name: str = "NexoAI Hub"
    app_version: str = "0.4.0"

    app_env: Literal[
        "development",
        "testing",
        "production",
    ] = "development"

    app_host: str = "127.0.0.1"

    app_port: int = Field(
        default=8000,
        ge=1,
        le=65535,
    )

    debug: bool = False

    # API
    api_prefix: str = "/api/v1"

    log_level: Literal[
        "DEBUG",
        "INFO",
        "WARNING",
        "ERROR",
        "CRITICAL",
    ] = "INFO"

    # Database
    database_url: str = "sqlite:///./data/nexoai.db"
    database_echo: bool = False

    # Security
    jwt_secret_key: SecretStr
    jwt_algorithm: Literal["HS256"] = "HS256"

    jwt_access_token_expire_minutes: int = Field(
        default=30,
        ge=1,
        le=1440,
    )

    jwt_issuer: str = "nexoai-hub"
    jwt_audience: str = "nexoai-hub-api"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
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

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(
        cls,
        value: SecretStr,
    ) -> SecretStr:
        secret = value.get_secret_value()

        if len(secret) < 64:
            raise ValueError("JWT_SECRET_KEY debe tener al menos 64 caracteres.")

        return value

    @model_validator(mode="after")
    def validate_production_security(self) -> Self:
        if self.app_env == "production":
            if self.debug:
                raise ValueError("DEBUG debe estar desactivado en produccion.")

            if self.database_echo:
                raise ValueError("DATABASE_ECHO debe estar desactivado en produccion.")

            if self.log_level == "DEBUG":
                raise ValueError("LOG_LEVEL no puede ser DEBUG en produccion.")

        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
