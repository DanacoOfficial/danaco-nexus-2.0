# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki systemd składnika: porty, konta, ścieżki projektu i utwardzenie zgodne z rejestrem."""

import re
from pathlib import Path

import pytest

UNITS = Path(__file__).resolve().parents[2] / "deploy" / "systemd"
API_UNITS = {
    "danaco-nexus-identity.service": ("production", "nexus-identity", 9210, 9211),
    "danaco-nexus-identity-test.service": ("test", "nexus-identity-test", 9217, 9218),
    "danaco-nexus-identity-staging.service": (
        "staging",
        "nexus-identity-przedsionek",
        9215,
        9216,
    ),
}
WORKER_UNITS = {
    "danaco-nexus-identity-worker.service": ("production", "nexus-identity"),
    "danaco-nexus-identity-worker-test.service": ("test", "nexus-identity-test"),
    "danaco-nexus-identity-worker-staging.service": ("staging", "nexus-identity-przedsionek"),
}


def lines(name: str) -> list[str]:
    return (UNITS / name).read_text(encoding="utf-8").splitlines()


def test_unit_files_are_exactly_the_expected_set() -> None:
    assert {path.name for path in UNITS.glob("*.service")} == set(API_UNITS) | set(WORKER_UNITS)


@pytest.mark.parametrize(("name", "expected"), API_UNITS.items())
def test_api_unit_has_ports_account_and_entry_point(
    name: str, expected: tuple[str, str, int, int]
) -> None:
    environment, account, http, internal = expected
    content = lines(name)
    assert f"User={account}" in content
    assert f"Environment=NEXUS_IDENTITY_ENVIRONMENT={environment}" in content
    assert f"Environment=NEXUS_IDENTITY_HTTP_PORT={http}" in content
    assert f"Environment=NEXUS_IDENTITY_INTERNAL_PORT={internal}" in content
    assert any(line.endswith("/.venv/bin/nexus-identity-api") for line in content)


@pytest.mark.parametrize(("name", "expected"), WORKER_UNITS.items())
def test_worker_unit_has_no_ports(name: str, expected: tuple[str, str]) -> None:
    environment, account = expected
    content = lines(name)
    assert f"User={account}" in content
    assert f"Environment=NEXUS_IDENTITY_ENVIRONMENT={environment}" in content
    assert not any("_PORT=" in line for line in content)
    assert any(line.endswith("/.venv/bin/nexus-identity-worker") for line in content)


@pytest.mark.parametrize("name", [*API_UNITS, *WORKER_UNITS])
def test_every_unit_follows_resource_rules(name: str) -> None:
    text = "\n".join(lines(name))
    assert "RequiresMountsFor=/danaco-nexus/danaco-projects/danaco-nexus-2.0 /danaco-nexus/danaco-services" in text
    assert "OnFailure=danaco-powiadom@%n.service" in text
    assert "NoNewPrivileges=true" in text
    assert "MemorySwapMax=0" in text
    assert re.search(r"(^|[ =:])/danaco/", text) is None
    assert "LoadCredential=valkey-password:/etc/danaco/nexus-home/" in text
    assert "/secrets/valkey-haslo" in text


def test_staging_limits_are_half_of_production() -> None:
    assert "MemoryMax=2G" in lines("danaco-nexus-identity.service")
    assert "MemoryMax=1G" in lines("danaco-nexus-identity-staging.service")
    assert "MemoryMax=4G" in lines("danaco-nexus-identity-worker-test.service")
    assert "MemoryMax=2G" in lines("danaco-nexus-identity-worker-staging.service")
