# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_problems.py
# Responsibility:   Implements test_problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Katalog błędów RFC 9457: typ, tytuł i opis dla każdego statusu."""

import json

import pytest
from starlette.requests import Request

from nexus_identity.problems import PROBLEM_MEDIA_TYPE, problem

BASE = "https://danaco-nexus.pl/problems/"
EXPECTED = {
    400: ("bad-request", "Nieprawidłowe żądanie", None),
    403: (
        "forbidden",
        "Brak uprawnienia do tej operacji",
        "Ta operacja nie jest dostępna w tym miejscu.",
    ),
    404: ("not-found", "Nie znaleziono", "Nie ma takiego zasobu."),
    405: (
        "bad-request",
        "Nieprawidłowe żądanie",
        "Ta metoda nie jest obsługiwana dla tego adresu.",
    ),
    422: ("validation-failed", "Niepoprawne dane", "Żądanie nie spełnia opisu API."),
    500: ("internal-error", "Wystąpił błąd. Spróbuj ponownie", None),
}


def make_request() -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/zasob",
        "query_string": b"",
        "headers": [(b"x-request-id", b"r-7")],
        "scheme": "http",
        "server": ("identity", 80),
    }
    return Request(scope)


@pytest.mark.parametrize("status", sorted(EXPECTED))
def test_problem_body_matches_catalog(status: int) -> None:
    kind, title, detail = EXPECTED[status]
    response = problem(make_request(), status)
    body = {
        "type": f"{BASE}{kind}",
        "title": title,
        "status": status,
        "instance": "/zasob",
        "request_id": "r-7",
    }
    if detail is not None:
        body["detail"] = detail
    assert response.status_code == status
    assert response.media_type == PROBLEM_MEDIA_TYPE
    assert json.loads(bytes(response.body)) == body


def test_unknown_status_falls_back_to_internal_error_type() -> None:
    body = problem(make_request(), 418).body
    assert b"internal-error" in body

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
