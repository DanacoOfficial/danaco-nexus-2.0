from enum import StrEnum
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

COMPONENT_ID = "home"


class Environment(StrEnum):
    PRODUCTION = "production"
    STAGING = "staging"
    TEST = "test"
    DEVELOPMENT = "development"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NEXUS_HOME_", extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    version: str = "0.0.0"
    host: str = "127.0.0.1"
    http_port: int = Field(default=9200, ge=1, le=65535)
    internal_port: int = Field(default=9201, ge=1, le=65535)
    database_url: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
