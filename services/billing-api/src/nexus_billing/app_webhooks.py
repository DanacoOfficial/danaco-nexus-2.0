# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Aplikacja na porcie webhooków: przyjmowanie zdarzeń Stripe i pętle w tle."""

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
    return create_base_app("nexus-billing-webhooks", settings, engine=engine, verifier=verifier)
