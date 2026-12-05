# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/api_helpers.py
# Responsibility:   Implements api_helpers.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from pathlib import Path

import httpx
from fastapi import FastAPI
from nexus_builder_domain.health import Check, HealthRegistry
from nexus_builder_domain.metrics import Metrics
from nexus_builder_domain.settings import Role, Settings


def make_settings(role: Role, blob_store: Path, **changes: object) -> Settings:
    base = Settings(
        role=role,
        environment="test",
        http_port=None if role is Role.WORKER else 19410,
        metrics_port=19411,
        database_url="postgresql://localhost/test",
        valkey_url="valkey://localhost:6379/0",
        jwks_url="http://127.0.0.1:1/jwks.json",
        blob_store_path=blob_store,
        log_level="INFO",
        health_refresh_seconds=10,
        version="0.0.0",
    )
    return Settings(**{**base.__dict__, **changes})


def client(app: FastAPI) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


def new_health() -> HealthRegistry:
    return HealthRegistry(refresh_seconds=10)


def new_metrics() -> Metrics:
    return Metrics.create("0.0.0", "api")


async def check_passes(check: Check) -> bool:
    registry = new_health()
    registry.register("probe", check)
    await registry.refresh()
    return registry.ready

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
