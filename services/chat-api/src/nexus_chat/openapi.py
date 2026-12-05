# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/src/nexus_chat/openapi.py
# Responsibility:   Implements openapi.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Opis OpenAPI 3.1 składnika generowany z kodu obu aplikacji.

Zgodnie z rozdziałem „Adresy, format, opis” konwencji API w overview.md.
"""

import json
from typing import Any

from nexus_api_contracts.problems import MEDIA_TYPE

from nexus_chat.app import create_api_app
from nexus_chat.internal_app import create_internal_app
from nexus_chat.runtime import Runtime

PROBLEM_REF = {"$ref": "#/components/schemas/Problem"}
GENERATED_VALIDATION_SCHEMAS = ("HTTPValidationError", "ValidationError")
HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")
PROBLEM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "title": "Problem",
    "description": "Błąd RFC 9457 z katalogu problems.json; pola rozszerzeń zależą od typu.",
    "required": ["type", "title", "status", "detail", "instance", "request_id"],
    "properties": {
        "type": {"type": "string", "format": "uri"},
        "title": {"type": "string"},
        "status": {"type": "integer"},
        "detail": {"type": "string"},
        "instance": {"type": "string"},
        "request_id": {"type": "string", "format": "uuid"},
    },
    "additionalProperties": True,
}


def _use_problem_for_validation_errors(paths: dict[str, Any]) -> None:
    """FastAPI opisuje 422 własnym schematem, a usługa odpowiada `application/problem+json`."""
    for operations in paths.values():
        for method in HTTP_METHODS:
            response = operations.get(method, {}).get("responses", {}).get("422")
            if response is not None:
                response["content"] = {MEDIA_TYPE: {"schema": PROBLEM_REF}}


def build_document(runtime: Runtime) -> dict[str, Any]:
    """Trasy API i trasy wewnętrzne w jednym dokumencie; kolejność ścieżek jest stała."""
    api = create_api_app(runtime).openapi()
    internal = create_internal_app(runtime).openapi()
    paths = {**api["paths"], **internal["paths"]}
    _use_problem_for_validation_errors(paths)
    schemas = {
        **api.get("components", {}).get("schemas", {}),
        **internal.get("components", {}).get("schemas", {}),
    }
    for name in GENERATED_VALIDATION_SCHEMAS:
        schemas.pop(name, None)
    schemas["Problem"] = PROBLEM_SCHEMA
    return {
        **api,
        "paths": dict(sorted(paths.items())),
        "components": {"schemas": dict(sorted(schemas.items()))},
    }


def render(document: dict[str, Any]) -> str:
    return json.dumps(document, ensure_ascii=False, indent=2, sort_keys=True) + "\n"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
