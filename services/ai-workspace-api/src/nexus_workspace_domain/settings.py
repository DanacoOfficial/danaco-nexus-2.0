# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_domain/settings.py
# Responsibility:   Implements settings.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ustawienia procesów modułu workspace, czytane ze zmiennych środowiskowych `DANACO_NEXUS_2_WORKSPACE_*`."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

READY_CACHE_SECONDS = 30.0


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="DANACO_NEXUS_2_WORKSPACE_", extra="ignore")

    database_url: str | None = None
    http_host: str = "127.0.0.1"
    http_port: int = Field(default=9400, ge=1, le=65535)
    metrics_port: int = Field(default=9401, ge=1, le=65535)
    ready_cache_seconds: float = Field(default=READY_CACHE_SECONDS, ge=0, le=READY_CACHE_SECONDS)
    check_timeout_seconds: float = Field(default=2.0, gt=0, le=10)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
