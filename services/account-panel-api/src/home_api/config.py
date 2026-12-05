# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/config.py
# Responsibility:   Implements config.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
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
    model_config = SettingsConfigDict(env_prefix="DANACO_NEXUS_2_HOME_", extra="ignore")

    environment: Environment = Environment.DEVELOPMENT
    version: str = "0.0.0"
    host: str = "127.0.0.1"
    http_port: int = Field(default=9200, ge=1, le=65535)
    internal_port: int = Field(default=9201, ge=1, le=65535)
    database_url: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
