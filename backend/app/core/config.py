from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development")
    log_level: str = Field(default="INFO")
    database_url: str = Field(
        default="postgresql+psycopg://empleotech:change_me_local_dev@localhost:5432/empleotech_mx"
    )
    cors_origins: str = Field(default="http://localhost:8501,http://127.0.0.1:8501")

    # Gemini API (free tier)
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-2.5-flash")

    # ETL settings
    usd_to_mxn_rate: float = Field(default=18.5, gt=0)
    etl_max_pages_per_source: int = Field(default=3, ge=1, le=20)
    http_timeout_seconds: float = Field(default=20.0, gt=0)

    # Optional Adzuna free developer API
    adzuna_app_id: str = Field(default="")
    adzuna_app_key: str = Field(default="")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
