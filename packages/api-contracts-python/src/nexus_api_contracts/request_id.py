# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/request_id.py
# Responsibility:   Implements request_id.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Nagłówek `X-Request-Id` (overview.md, załącznik „Konwencje API”, sekcja `X-Request-Id`): UUID kanoniczny, małe litery."""

import re
import uuid
from collections.abc import Mapping

HEADER = "X-Request-Id"
_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def new_request_id() -> str:
    return str(uuid.uuid4())


def is_valid_request_id(value: object) -> bool:
    return isinstance(value, str) and _PATTERN.fullmatch(value) is not None


def resolve_request_id(headers: Mapping[str, str]) -> str:
    """Zwraca identyfikator z żądania albo nadaje nowy, gdy brak go lub jest niepoprawny."""
    for name, value in headers.items():
        if name.lower() == HEADER.lower():
            candidate = value.strip().lower()
            if is_valid_request_id(candidate):
                return candidate
            break
    return new_request_id()


def response_headers(request_id: str) -> dict[str, str]:
    return {HEADER: request_id}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
