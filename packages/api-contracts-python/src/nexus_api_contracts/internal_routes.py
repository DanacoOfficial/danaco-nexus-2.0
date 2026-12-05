# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/internal_routes.py
# Responsibility:   Implements internal_routes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Trasy wewnętrzne i lista klientów `x-nexus-clients` (overview.md, załączniki „Konwencje API”,
sekcja „Adresy, format, opis”, oraz „Uwierzytelnianie między usługami”)."""

import re
from collections.abc import Mapping, Sequence
from typing import Any

from nexus_api_contracts.problems import ProblemError

CLIENTS_EXTENSION = "x-nexus-clients"
_INTERNAL_PATH = re.compile(r"^/api/[a-z]+/v1/internal/")
SERVICE_ROUTES_OUTSIDE_INTERNAL = frozenset(
    {("get", "/api/billing/v1/entitlements/{sub}"), ("post", "/oauth/introspect")}
)
_HTTP_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")


def is_internal_route(method: str, path: str) -> bool:
    return (
        bool(_INTERNAL_PATH.match(path))
        or (method.lower(), path) in SERVICE_ROUTES_OUTSIDE_INTERNAL
    )


def check_client_allowed(allowed_clients: Sequence[str], client_id: str | None) -> None:
    if client_id is None or client_id not in allowed_clients:
        raise ProblemError(
            "forbidden",
            "Ten klient nie może wywołać tej trasy.",
            reason="client_not_allowed",
        )


def routes_without_clients(openapi: Mapping[str, Any]) -> list[str]:
    """Funkcja zwraca trasy wewnętrzne OpenAPI bez niepustej listy `x-nexus-clients` (wynik: `METODA
    /ścieżka`)."""
    violations = []
    for path, operations in openapi.get("paths", {}).items():
        for method in _HTTP_METHODS:
            operation = operations.get(method)
            if operation is None or not is_internal_route(method, path):
                continue
            clients = operation.get(CLIENTS_EXTENSION)
            if not isinstance(clients, list) or not clients:
                violations.append(f"{method.upper()} {path}")
    return sorted(violations)


def clients_of(openapi: Mapping[str, Any], method: str, path: str) -> list[str]:
    operation = openapi["paths"][path][method.lower()]
    return list(operation.get(CLIENTS_EXTENSION, []))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
