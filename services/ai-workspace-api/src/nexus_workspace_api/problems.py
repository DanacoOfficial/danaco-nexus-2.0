# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_api/problems.py
# Responsibility:   Implements problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odpowiedzi błędów w formacie RFC 9457 (`application/problem+json`)."""

from __future__ import annotations

import uuid

from fastapi import Request
from fastapi.responses import JSONResponse

PROBLEM_BASE = "https://danaco-nexus.pl/problems"
REQUEST_ID_HEADER = "X-Request-Id"


def problem_response(
    request: Request, *, status: int, problem_type: str, title: str, detail: str
) -> JSONResponse:
    request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
    return JSONResponse(
        {
            "type": f"{PROBLEM_BASE}/{problem_type}",
            "title": title,
            "status": status,
            "detail": detail,
            "instance": request.url.path,
            "request_id": request_id,
        },
        status_code=status,
        media_type="application/problem+json",
        headers={REQUEST_ID_HEADER: request_id},
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
