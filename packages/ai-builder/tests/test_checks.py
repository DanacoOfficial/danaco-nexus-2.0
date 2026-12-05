# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/tests/test_checks.py
# Responsibility:   Implements test_checks.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import stat
from pathlib import Path

import httpx
import pytest
from api_helpers import check_passes, make_settings
from nexus_builder_api.checks import (
    blob_store_readable_check,
    blob_store_writable_check,
    jwks_check,
    register_checks,
)
from nexus_builder_domain.health import HealthRegistry
from nexus_builder_domain.settings import Role, SettingsError


def _jwks_transport(status: int, body: dict[str, object]) -> httpx.MockTransport:
    return httpx.MockTransport(lambda request: httpx.Response(status, json=body))


async def test_jwks_check_accepts_document_with_keys() -> None:
    check = jwks_check("http://identity/jwks", _jwks_transport(200, {"keys": [{"kid": "a"}]}))
    assert await check_passes(check)


@pytest.mark.parametrize(
    ("status", "body"), [(200, {"keys": []}), (200, {}), (500, {"keys": [{"kid": "a"}]})]
)
async def test_jwks_check_rejects_empty_or_failed_response(
    status: int, body: dict[str, object]
) -> None:
    with pytest.raises((ValueError, httpx.HTTPStatusError)):
        await jwks_check("http://identity/jwks", _jwks_transport(status, body))()


async def test_writable_blob_store_leaves_no_probe_file(tmp_path: Path) -> None:
    await blob_store_writable_check(tmp_path)()
    assert list(tmp_path.iterdir()) == []


async def test_writable_blob_store_fails_for_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        await blob_store_writable_check(tmp_path / "brak")()


async def test_writable_blob_store_fails_for_read_only_directory(tmp_path: Path) -> None:
    tmp_path.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        with pytest.raises(PermissionError):
            await blob_store_writable_check(tmp_path)()
    finally:
        tmp_path.chmod(stat.S_IRWXU)


async def test_readable_blob_store_accepts_read_only_directory(tmp_path: Path) -> None:
    tmp_path.chmod(stat.S_IRUSR | stat.S_IXUSR)
    try:
        assert await check_passes(blob_store_readable_check(tmp_path))
    finally:
        tmp_path.chmod(stat.S_IRWXU)


async def test_readable_blob_store_rejects_missing_directory(tmp_path: Path) -> None:
    with pytest.raises(PermissionError):
        await blob_store_readable_check(tmp_path / "brak")()


@pytest.mark.parametrize(
    ("role", "names"),
    [
        (Role.API, {"database", "valkey", "jwks", "blob_store"}),
        (Role.HOSTING, {"database", "valkey", "blob_store"}),
        (Role.WORKER, {"database", "valkey"}),
    ],
)
def test_checks_registered_per_role(role: Role, names: set[str], tmp_path: Path) -> None:
    health = HealthRegistry(refresh_seconds=10)
    register_checks(make_settings(role, tmp_path), health)
    assert set(health.checks) == names


@pytest.mark.parametrize("missing", ["database_url", "valkey_url", "jwks_url"])
def test_missing_dependency_setting_is_a_configuration_error(missing: str, tmp_path: Path) -> None:
    health = HealthRegistry(refresh_seconds=10)
    settings = make_settings(Role.API, tmp_path, **{missing: None})
    with pytest.raises(SettingsError):
        register_checks(settings, health)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
