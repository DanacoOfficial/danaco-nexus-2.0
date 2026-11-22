# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Odpowiedź `/health/ready`: kształt `Check`.

Kontrakt gotowości: architektura-nexus.md, rozdział „Kontrola stanu, metryki i trasy operacyjne”,
oraz architektura-platforma.md, rozdział „Kontrakt gotowości i kontrole `doctor`”.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import BaseModel

from nexus_cloud.settings import Settings

COMPONENT_ID = "cloud"


@dataclass(frozen=True)
class Check:
    """`details` zawiera wyłącznie krótki kod przyczyny: bez ścieżek, adresów i treści wyjątków."""

    name: str
    ok: bool
    warning: bool = False
    details: str = ""


class CheckBody(BaseModel):
    name: str
    ok: bool
    warning: bool
    details: str


class ReadinessBody(BaseModel):
    status: str
    component: str
    environment: str
    version: str
    checks: list[CheckBody]


def build_report(settings: Settings, checks: Sequence[Check]) -> tuple[int, ReadinessBody]:
    """Status HTTP (503, gdy którakolwiek kontrola ma `ok=false`) i treść odpowiedzi."""
    healthy = all(check.ok for check in checks)
    body = ReadinessBody(
        status="ok" if healthy else "error",
        component=COMPONENT_ID,
        environment=settings.environment,
        version=settings.version,
        checks=[CheckBody(**vars(check)) for check in checks],
    )
    return (200 if healthy else 503), body
