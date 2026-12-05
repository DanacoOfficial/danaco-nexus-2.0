# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/contract_suite.py
# Responsibility:   Implements contract_suite.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Test kontraktowy wspólny (overview.md, załącznik „Konwencje API”, sekcja „Test kontraktowy wspólny”), uruchamiany przez repozytorium na własnym API.

Repozytorium opisuje swoje API obiektem `ContractTarget` (jak wywołać żądanie, dokument OpenAPI
i po jednym przypadku na oczekiwany status), a `assert_contract` zgłasza wszystkie naruszenia naraz.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from nexus_api_contracts.internal_routes import routes_without_clients
from nexus_api_contracts.problems import MEDIA_TYPE, check_document
from nexus_api_contracts.request_id import HEADER, is_valid_request_id


@dataclass(frozen=True)
class ContractCase:
    method: str
    path: str
    headers: Mapping[str, str] = field(default_factory=dict)
    json: Any = None


@dataclass(frozen=True)
class ContractResponse:
    status: int
    headers: Mapping[str, str]
    body: Any
    text: str


@dataclass(frozen=True)
class ContractTarget:
    send: Callable[[ContractCase], ContractResponse]
    openapi: Mapping[str, Any]
    unauthenticated: ContractCase
    forbidden: ContractCase
    missing: ContractCase
    invalid: ContractCase
    server_error: ContractCase
    other_account_resource: ContractCase
    exception_marker: str
    free_account_premium: ContractCase | None = None


class Sender(Protocol):
    send: Callable[[ContractCase], ContractResponse]


def _header(response: ContractResponse, name: str) -> str | None:
    return next((v for k, v in response.headers.items() if k.lower() == name.lower()), None)


def problem_violations(target: Sender, case: ContractCase, expected_status: int) -> list[str]:
    response = target.send(case)
    label = f"{case.method} {case.path}"
    if response.status != expected_status:
        return [f"{label}: status {response.status} zamiast {expected_status}"]
    issues = []
    if not (_header(response, "Content-Type") or "").startswith(MEDIA_TYPE):
        issues.append(f"{label}: Content-Type inny niż {MEDIA_TYPE}")
    if not is_valid_request_id(_header(response, HEADER)):
        issues.append(f"{label}: brak poprawnego nagłówka {HEADER}")
    document = response.body if isinstance(response.body, dict) else {}
    issues += [f"{label}: {issue}" for issue in check_document(document)]
    if document.get("request_id") != _header(response, HEADER):
        issues.append(f"{label}: request_id w treści różni się od nagłówka {HEADER}")
    if document.get("instance") != case.path:
        issues.append(f"{label}: instance różni się od ścieżki żądania")
    return issues


def server_error_violations(target: ContractTarget) -> list[str]:
    issues = problem_violations(target, target.server_error, 500)
    response = target.send(target.server_error)
    leaked = target.exception_marker in response.text or "Traceback" in response.text
    return [*issues, "odpowiedź 500 zawiera treść wyjątku"] if leaked else issues


def contract_violations(target: ContractTarget) -> list[str]:
    issues = [
        *problem_violations(target, target.unauthenticated, 401),
        *problem_violations(target, target.forbidden, 403),
        *problem_violations(target, target.missing, 404),
        *problem_violations(target, target.invalid, 422),
        *problem_violations(target, target.other_account_resource, 404),
        *server_error_violations(target),
    ]
    if target.free_account_premium is not None:
        issues += problem_violations(target, target.free_account_premium, 402)
    issues += [
        f"trasa wewnętrzna bez x-nexus-clients: {route}"
        for route in routes_without_clients(target.openapi)
    ]
    return issues


def assert_contract(target: ContractTarget) -> None:
    issues = contract_violations(target)
    if issues:
        raise AssertionError("naruszenia kontraktu wspólnego:\n" + "\n".join(issues))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
