"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object. Values come from environment / `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Core
    environment: str = Field(default="development")
    secret_key: str = Field(default="dev-insecure-secret-change-me")
    encryption_key: str = Field(default="")
    access_token_expire_minutes: int = Field(default=60 * 24)
    algorithm: str = Field(default="HS256")

    # Database
    database_url: str | None = Field(default=None)
    postgres_user: str = Field(default="deriv")
    postgres_password: str = Field(default="deriv")
    postgres_db: str = Field(default="deriv_ai")
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432)

    # Deriv API
    deriv_app_id: str = Field(default="1089")
    deriv_api_url: str = Field(default="wss://ws.derivws.com/websockets/v3")
    deriv_oauth_redirect_url: str = Field(default="http://localhost:5173/oauth/callback")

    # Auto-trading safety switches
    auto_trading_enabled: bool = Field(default=False)
    deriv_demo_only: bool = Field(default=True)

    # Notifications
    telegram_bot_token: str = Field(default="")
    telegram_chat_id: str = Field(default="")
    smtp_host: str = Field(default="")
    smtp_port: int = Field(default=587)
    smtp_user: str = Field(default="")
    smtp_password: str = Field(default="")
    smtp_from: str = Field(default="alerts@deriv-ai.local")

    # CORS
    cors_origins: list[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"]
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def sqlalchemy_database_uri(self) -> str:
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
