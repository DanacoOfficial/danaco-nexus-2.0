# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_problems.py
# Responsibility:   Implements test_problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json

from api_helpers import client
from fastapi import FastAPI
from nexus_builder_api.problems import install_problem_handlers, problem


def _app() -> FastAPI:
    app = FastAPI()
    install_problem_handlers(app)

    @app.get("/numbers/{value}")
    async def number(value: int) -> dict[str, int]:
        return {"value": value}

    return app


async def test_unknown_route_returns_problem() -> None:
    async with client(_app()) as http:
        response = await http.get("/brak")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Nie znaleziono zasobu",
        "status": 404,
    }


async def test_wrong_method_returns_problem() -> None:
    async with client(_app()) as http:
        response = await http.post("/numbers/1")
    assert response.status_code == 405
    assert response.json()["title"] == "Metoda niedozwolona"


async def test_validation_error_does_not_leak_input() -> None:
    async with client(_app()) as http:
        response = await http.get("/numbers/tajne")
    assert response.status_code == 422
    assert "tajne" not in response.text
    assert response.json()["detail"] == "Żądanie nie spełnia opisu API."


def test_problem_without_detail_has_no_detail_field() -> None:
    assert b"detail" not in problem(500).body


def test_titles_for_validation_and_internal_errors() -> None:
    assert _body(422)["title"] == "Nieprawidłowe dane żądania"
    assert _body(500)["title"] == "Błąd wewnętrzny"
    assert _body(418)["title"] == "Błąd"


def _body(status: int) -> dict[str, object]:
    return dict(json.loads(bytes(problem(status).body)))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
