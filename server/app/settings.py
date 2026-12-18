"""Typed application settings loaded from environment variables."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class SettingsError(RuntimeError):
    """Raised when required configuration is missing or invalid."""


class DatabaseSettings(BaseSettings):
    """Minimal settings for database migrations without full runtime secrets."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = Field(min_length=1, alias="DATABASE_URL")


class Settings(BaseSettings):
    """Application settings sourced strictly from environment or `.env`."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = Field(alias="APP_ENV")
    database_url: str = Field(min_length=1, alias="DATABASE_URL")
    session_secret: SecretStr = Field(min_length=32, alias="SESSION_SECRET")
    data_dir: str = Field(default="./data/parquet", min_length=1, alias="DATA_DIR")
    allowed_origins: str = Field(default="http://localhost:3000", alias="ALLOWED_ORIGINS")
    cookie_secure: bool = Field(default=False, alias="COOKIE_SECURE")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache validated settings, raising a clear error on missing keys.

    Invariants:
        Never includes secret field values in exception messages.
    """
    try:
        return Settings()  # type: ignore[call-arg]
    except ValidationError as exc:
        missing_or_invalid = sorted(
            {".".join(str(part) for part in err["loc"]) or "unknown" for err in exc.errors()}
        )
        fields = ", ".join(missing_or_invalid)
        raise SettingsError(
            f"Missing or invalid required configuration for: {fields}. "
            "Check your environment or .env file (see .env.example)."
        ) from None


def get_database_url() -> str:
    """Return validated DATABASE_URL from environment or `.env` for migrations."""
    try:
        return DatabaseSettings().database_url  # type: ignore[call-arg]
    except ValidationError:
        raise SettingsError(
            "Missing or invalid required configuration for: DATABASE_URL. "
            "Set DATABASE_URL in your environment or .env file."
        ) from None
