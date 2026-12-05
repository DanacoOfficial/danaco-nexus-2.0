# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/contract/test_openapi.py
# Responsibility:   Implements test_openapi.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`contracts/schemas/chat/openapi.json` jest aktualnym opisem tras usługi, generowanym z kodu."""

import json
from dataclasses import replace
from pathlib import Path

from nexus_chat.openapi import build_document, render
from support.runtime_factory import answering_runtime

DOCUMENT = Path(__file__).resolve().parents[4] / "contracts" / "schemas" / "chat" / "openapi.json"


def test_file_matches_document_generated_from_code() -> None:
    """Wersja dokumentu to wersja zastępcza generatora (`tools/chat-generate-openapi.py`)."""
    runtime = answering_runtime()
    runtime.settings = replace(runtime.settings, version="0.0.0")
    assert DOCUMENT.read_text(encoding="utf-8") == render(build_document(runtime))


def test_document_is_openapi_3_1_with_health_and_metrics_routes() -> None:
    document = json.loads(DOCUMENT.read_text(encoding="utf-8"))
    assert document["openapi"].startswith("3.1")
    assert {"/health/live", "/health/ready", "/metrics"} <= set(document["paths"])


def test_document_describes_problem_schema() -> None:
    document = json.loads(DOCUMENT.read_text(encoding="utf-8"))
    assert document["components"]["schemas"]["Problem"]["title"] == "Problem"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
