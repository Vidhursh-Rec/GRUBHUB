"""The one place where settings and secrets enter the project."""

from pathlib import Path

from pydantic import SecretStr, ValidationError, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class ConfigError(Exception):
    """Settings are missing or blank. The message holds names only, never values."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore", env_file_encoding="utf-8")

    supabase_db_url: SecretStr
    r2_account_id: str
    r2_access_key_id: SecretStr
    r2_secret_access_key: SecretStr
    r2_bucket: str
    duckdb_path: Path = Path("data/warehouse.duckdb")

    @field_validator("*", mode="before")
    @classmethod
    def _strip_and_reject_blank(cls, value: object) -> object:
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("blank")
        return value

    @field_validator("duckdb_path")
    @classmethod
    def _start_from_project_root(cls, value: Path) -> Path:
        # Joining with an absolute path keeps the absolute path unchanged.
        return PROJECT_ROOT / value


def load_settings(env_file: Path | None = PROJECT_ROOT / ".env") -> Settings:
    """Read settings from environment variables, then from env_file."""
    try:
        return Settings(_env_file=env_file)
    except ValidationError as error:
        names = sorted({str(item["loc"][0]).upper() for item in error.errors()})
    # Raised outside the except block: pydantic's error can contain secret input values.
    message = f"Missing or blank settings: {', '.join(names)}. See .env.example."
    raise ConfigError(message) from None
