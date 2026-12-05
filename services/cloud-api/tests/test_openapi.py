# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/tests/test_openapi.py
# Responsibility:   Implements test_openapi.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
import runpy
from pathlib import Path

from nexus_api_contracts.internal_routes import routes_without_clients

from nexus_cloud.openapi import build_document, render
from nexus_cloud.runtime import Runtime

REPOSITORY = Path(__file__).resolve().parents[3]
GENERATOR = REPOSITORY / "tools" / "cloud-generate-openapi.py"
COMMITTED = REPOSITORY / "contracts" / "schemas" / "cloud" / "openapi.json"


def offline_runtime() -> Runtime:
    module = runpy.run_path(str(GENERATOR))
    return Runtime.open(module["offline_settings"]())


def test_committed_document_matches_code() -> None:
    generated = render(build_document(offline_runtime()))
    assert COMMITTED.read_text(encoding="utf-8") == generated, (
        "contracts/schemas/cloud/openapi.json różni się od kodu; uruchom tools/cloud-generate-openapi.py"
    )


def test_document_is_openapi_31_with_health_and_me() -> None:
    document = json.loads(COMMITTED.read_text(encoding="utf-8"))
    assert document["openapi"].startswith("3.1")
    assert {"/health/live", "/health/ready", "/api/cloud/v1/me", "/metrics"} <= set(
        document["paths"]
    )


def test_every_internal_route_declares_clients() -> None:
    assert routes_without_clients(build_document(offline_runtime())) == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
