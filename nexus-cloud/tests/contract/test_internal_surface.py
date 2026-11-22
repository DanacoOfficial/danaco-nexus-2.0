# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Powierzchnia wewnętrzna usługi: port 9291 i `/metrics` poza Caddy, brak tras `healthz`/`readyz`."""

import re
from pathlib import Path

from nexus_cloud import ports

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "apps" / "api" / "src"
CADDY_FILES = sorted((ROOT / "deploy" / "caddy").glob("*.caddy"))
OBSOLETE_HEALTH_ROUTES = re.compile(r"healthz|readyz")


def exposes_internal_surface(caddy_text: str) -> bool:
    """Plik Caddy nie może kierować ruchu na port wewnętrzny ani wystawiać `/metrics`."""
    return str(ports.INTERNAL_PORT) in caddy_text or "/metrics" in caddy_text


def test_checker_detects_internal_port_and_metrics() -> None:
    assert exposes_internal_surface(f"reverse_proxy 127.0.0.1:{ports.INTERNAL_PORT}")
    assert exposes_internal_surface("handle /metrics { respond 200 }")
    assert not exposes_internal_surface(f"reverse_proxy 127.0.0.1:{ports.API_PORT}")


def test_caddy_files_do_not_expose_internal_surface() -> None:
    offenders = [
        path.name
        for path in CADDY_FILES
        if exposes_internal_surface(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []


def test_source_has_no_obsolete_health_routes() -> None:
    offenders = [
        str(path.relative_to(ROOT))
        for path in SOURCE.rglob("*.py")
        if OBSOLETE_HEALTH_ROUTES.search(path.read_text(encoding="utf-8"))
    ]
    assert offenders == []
