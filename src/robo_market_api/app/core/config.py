"""
Application configuration management using environment variables.
"""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Annotated, List, Optional
from uuid import UUID

from pydantic import AnyHttpUrl, Field, SecretStr

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:
    # Fallback if pydantic_settings is not installed directly
    from pydantic import BaseModel as BaseSettings  # type: ignore

    SettingsConfigDict = None  # type: ignore

try:
    _DEFAULT_API_VERSION = version("robo-market-search")
except PackageNotFoundError:
    _DEFAULT_API_VERSION = "1.15.0"  # x-release-please-version


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ROBO_STORE_PLUGINS: str = ""

    API_TITLE: str = "Robo Market Search REST API"
    API_DESCRIPTION: str = (
        "Production-ready HTTP REST API providing unified hardware component search, "
        "store price comparison, cart optimization, and AI agent integration for Turkish electronics market."
    )
    API_VERSION: str = _DEFAULT_API_VERSION
    API_V1_PREFIX: str = "/api/v1"

    CORS_ORIGINS: List[str] = ["*"]

    ROBO_WATCH_DB_PATH: Path = Path.home() / ".local" / "share" / "robo_market_search" / "watchlist.db"
    ROBO_WATCH_INTERVAL_SECONDS: Annotated[int, Field(ge=60)] = 900
    ROBO_HEALTH_DB_PATH: Path = Path.home() / ".local" / "share" / "robo_market_search" / "provider_health.db"
    ROBO_WORKSPACE_DB_PATH: Path = Path.home() / ".local" / "share" / "robo_market_search" / "workspaces.db"
    ROBO_DATABASE_URL: Optional[str] = None
    ROBO_REQUIRE_WORKSPACE_AUTH: bool = False
    ROBO_COMPONENT_CATALOG_PATH: Optional[Path] = None

    ROBO_WATCH_DELIVERY_KEY: Optional[UUID] = None
    ROBO_WATCH_WEBHOOK_URL: Optional[AnyHttpUrl] = None
    ROBO_WATCH_WEBHOOK_SECRET: Optional[SecretStr] = None
    ROBO_WATCH_TELEGRAM_TOKEN: Optional[SecretStr] = None
    ROBO_WATCH_TELEGRAM_CHAT_ID: Optional[str] = None

    # AI Agent & Direct OpenAI Connection Settings
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_BASE_URL: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4o"
    ROBO_AGENT_PROVIDER: str = "openai"
    ROBO_AGENT_KEY: Optional[str] = None
    ROBO_AGENT_BASE_URL: Optional[str] = None
    ROBO_AGENT_MODEL: Optional[str] = None

    if SettingsConfigDict is not None:
        model_config = SettingsConfigDict(
            env_file=".env",
            env_file_encoding="utf-8",
            case_sensitive=True,
            extra="ignore",
        )


settings = Settings()
