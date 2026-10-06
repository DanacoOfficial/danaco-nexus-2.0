"""Aplikacja na porcie HTTP: trasy klienta `/api/billing/v1/*` i `/health/*`.

Trasy usług (`/api/billing/v1/internal/*`, `/metrics`) działają wyłącznie w `app_internal`.
"""

from __future__ import annotations

from fastapi import FastAPI
from nexus_api_contracts import tokens
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.app_common import create_base_app
from nexus_billing.config import Settings


def create_app(
    settings: Settings | None = None,
    *,
    engine: AsyncEngine | None = None,
    verifier: tokens.TokenVerifier | None = None,
) -> FastAPI:
    return create_base_app("nexus-billing", settings, engine=engine, verifier=verifier)
