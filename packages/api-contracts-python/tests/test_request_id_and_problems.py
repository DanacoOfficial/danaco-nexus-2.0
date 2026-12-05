# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/tests/test_request_id_and_problems.py
# Responsibility:   Implements test_request_id_and_problems.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from nexus_api_contracts import problems, request_id


def test_valid_request_id_is_kept_and_lowercased():
    value = "0F1D2C3B-4A59-4E8F-9B7A-0C1D2E3F4A5B"
    assert request_id.resolve_request_id({"x-request-id": value}) == value.lower()


@pytest.mark.parametrize("headers", [{}, {"X-Request-Id": "not-a-uuid"}, {"X-Request-Id": ""}])
def test_missing_or_invalid_request_id_gets_new_one(headers):
    resolved = request_id.resolve_request_id(headers)
    assert request_id.is_valid_request_id(resolved)


def test_response_headers_carry_request_id():
    assert request_id.response_headers("abc") == {"X-Request-Id": "abc"}


def test_catalog_has_nineteen_types():
    assert len(problems.problem_catalog()) == 19


def test_document_contains_common_fields_and_extensions():
    error = problems.ProblemError("plan-limit-exceeded", "Limit planu.", limit_name="storage", plan="free")
    document = error.document(instance="/api/cloud/v1/files", request_id="r-1")
    assert document["status"] == 429
    assert document["type"].endswith("/plan-limit-exceeded")
    assert document["limit_name"] == "storage"
    assert problems.check_document(document) == []


def test_unknown_type_is_rejected():
    with pytest.raises(problems.UnknownProblemType):
        problems.ProblemError("nie-ma-takiego", "x")


def test_extension_outside_catalog_is_rejected():
    with pytest.raises(ValueError, match="niedozwolone"):
        problems.ProblemError("not-found", "x", dodatkowe=1)


def test_extension_with_value_outside_enum_is_rejected():
    with pytest.raises(ValueError, match="spoza"):
        problems.ProblemError("authentication-required", "x", reason="wymyslony")


def test_missing_required_extension_is_rejected():
    with pytest.raises(ValueError, match="brak wymaganych"):
        problems.ProblemError("validation-failed", "x")


def test_retry_after_header_follows_extension():
    error = problems.ProblemError("too-many-requests", "x", retry_after_seconds=7, limit_scope="ip")
    assert error.headers() == {"Content-Type": problems.MEDIA_TYPE, "Retry-After": "7"}


def test_internal_error_hides_cause():
    error = problems.internal_error()
    assert error.status == 500
    assert "Traceback" not in error.detail


def test_check_document_reports_violations():
    issues = problems.check_document(
        {"type": "https://obcy.example/x", "title": "t", "status": 400, "detail": "d"}
    )
    assert any("brak pola" in issue for issue in issues)
    assert any("spoza katalogu" in issue for issue in issues)


def test_check_document_reports_status_and_title_mismatch():
    document = problems.ProblemError("not-found", "x").document(instance="/a", request_id="r")
    document["status"] = 400
    document["title"] = "inny"
    assert len(problems.check_document(document)) == 2

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
