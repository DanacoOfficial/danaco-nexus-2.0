# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/qdrant_client.py
# Responsibility:   Implements qdrant_client.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Minimalny klient HTTP Qdranta na pętli zwrotnej: kod odpowiedzi, JSON i lista kolekcji."""

from __future__ import annotations

import http.client
import json
from typing import Any

TIMEOUT_SECONDS = 5.0


class QdrantError(RuntimeError):
    """Instancja Qdranta nie odpowiada albo odpowiedź nie ma oczekiwanego kształtu."""


def request(
    port: int,
    path: str,
    api_key: str | None = None,
    method: str = "GET",
    body: dict[str, Any] | None = None,
) -> tuple[int, Any]:
    """Żądanie do `127.0.0.1:<port><path>`; zwraca kod odpowiedzi i JSON (None, gdy treść nie jest JSON)."""
    headers = {"api-key": api_key} if api_key else {}
    payload = None
    if body is not None:
        payload = json.dumps(body)
        headers["content-type"] = "application/json"
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=TIMEOUT_SECONDS)
    try:
        connection.request(method, path, body=payload, headers=headers)
        response = connection.getresponse()
        content = response.read()
    except (OSError, http.client.HTTPException) as error:
        raise QdrantError(f"Qdrant na porcie {port} nie odpowiada: {error}") from error
    finally:
        connection.close()
    try:
        return response.status, json.loads(content)
    except ValueError:
        return response.status, None


def list_collections(port: int, admin_key: str) -> list[str]:
    """Nazwy wszystkich kolekcji instancji (wymaga klucza administratora)."""
    status, content = request(port, "/collections", admin_key)
    if status != 200:
        raise QdrantError(f"lista kolekcji na porcie {port}: HTTP {status}")
    try:
        return sorted(entry["name"] for entry in content["result"]["collections"])
    except (KeyError, TypeError) as error:
        raise QdrantError(
            f"lista kolekcji na porcie {port}: nieoczekiwany kształt odpowiedzi"
        ) from error

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
