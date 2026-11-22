# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostki składników z rejestru: render dla każdego składnika i środowiska (krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”)."""

from __future__ import annotations

from pathlib import Path

import pytest

from services.component_units import render_component_units
from services.environments import (
    ENVIRONMENTS,
    ServicePaths,
    UnknownEnvironment,
    environment,
    migrations_unit_name,
    target_name,
)
from services.registry import wczytaj_rejestr

REGISTRY = wczytaj_rejestr()
PATHS = ServicePaths(Path("/e"), Path("/r"), Path("/l"))


@pytest.mark.parametrize("env_name", list(ENVIRONMENTS))
def test_every_component_renders_target_and_optional_migrations(env_name: str) -> None:
    env = ENVIRONMENTS[env_name]
    for component in REGISTRY:
        code_id = component["id_kodu"]
        rendered = render_component_units(component, env, PATHS)
        assert target_name(env, code_id) in rendered
        has_database = bool(component["srodowiska"].get(env.registry_key, {}).get("baza"))
        assert (migrations_unit_name(env, code_id) in rendered) == has_database
        for text in rendered.values():
            assert "@" not in text.replace("danaco-nexus-2-powiadom@%n", "")


def test_unit_names_follow_environment_suffix() -> None:
    assert target_name(ENVIRONMENTS["production"], "billing") == "danaco-nexus-2-billing.target"
    assert target_name(ENVIRONMENTS["test"], "billing") == "danaco-nexus-2-billing-test.target"
    assert (
        migrations_unit_name(ENVIRONMENTS["staging"], "billing")
        == "danaco-nexus-2-billing-migrations-staging.service"
    )


def test_environment_accepts_only_three_identifiers() -> None:
    assert [environment(name).name for name in ("production", "test", "staging")] == [
        "production",
        "test",
        "staging",
    ]
    for name in ("produkcja", "przedsionek", "beta", "", "Production"):
        with pytest.raises(UnknownEnvironment):
            environment(name)
