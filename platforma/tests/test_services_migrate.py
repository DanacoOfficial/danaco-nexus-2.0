# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""`services migrate`, `run-migration` i jednostka migracji (krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”)."""

from __future__ import annotations

import configparser
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sandbox_cluster import AVAILABLE, BIN, LIBRARIES, sandbox_cluster, sandbox_registry
from server.database_clusters import CLUSTERS, cluster_databases
from server.database_psql import run_sql
from server.database_sql import create_component_database
from services import cli
from services.component_units import render_component_units, unit_values
from services.environments import (
    ENVIRONMENTS,
    STAGE_DIRECTORY,
    ServicePaths,
    find_component,
    migrations_unit_name,
)
from services.errors import SwitchError
from services.install import Deployment
from services.migration_runner import migration_command, run_migration
from services.registry import wczytaj_rejestr
from switch_fixtures import (
    COMPONENT,
    NEW,
    FakeCommands,
    accept,
    add_lock,
    add_release,
    make_deployment,
    set_staging_channel,
)

APPS = Path(__file__).resolve().parents[1] / "apps"


PATHS = ServicePaths(Path("/e"), Path("/r"), Path("/l"))


def _unit_text(env: str, code_id: str = COMPONENT) -> str:
    component = find_component(wczytaj_rejestr(), code_id)
    rendered = render_component_units(component, ENVIRONMENTS[env], PATHS)
    return rendered[migrations_unit_name(ENVIRONMENTS[env], code_id)]


def _unit(env: str) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    parser.read_string(_unit_text(env))
    return parser


def _variables(text: str) -> dict[str, str]:
    return dict(
        line.removeprefix("Environment=").split("=", 1)
        for line in text.splitlines()
        if line.startswith("Environment=")
    )


def test_migration_unit_connects_with_migrator_role_of_environment() -> None:
    component = find_component(wczytaj_rejestr(), COMPONENT)
    for env_name, env in ENVIRONMENTS.items():
        settings = component["srodowiska"][env.registry_key]
        variables = _variables(_unit_text(env_name))
        assert variables["PGUSER"] == settings["rola_migrator"]
        assert variables["PGUSER"].endswith("_migrator")
        assert variables["PGDATABASE"] == settings["baza"]
        service = _unit(env_name)["Service"]
        assert service["User"] == settings["konto"]
        assert service["Type"] == "oneshot"
        assert service["WorkingDirectory"] == f"/e/environments/{STAGE_DIRECTORY[env_name]}/nexus-chat/app"


def test_staging_unit_limits_are_half_of_production() -> None:
    production = _unit("production")["Service"]
    staging = _unit("staging")["Service"]
    assert production["MemoryMax"] == "1G"
    assert staging["MemoryMax"] == "512M"


def test_unit_values_use_cluster_of_environment() -> None:
    component = find_component(wczytaj_rejestr(), COMPONENT)
    values = unit_values(component, ENVIRONMENTS["staging"], PATHS)
    assert values["PG_PORT"] == "5434"
    assert values["PG_SOCKET_DIR"] == "/run/danaco-nexus-sockets/staging"


@pytest.fixture
def commands() -> FakeCommands:
    return FakeCommands()


@pytest.fixture
def deployment(tmp_path: Path, commands: FakeCommands) -> Deployment:
    deployment = make_deployment(tmp_path, commands)
    add_release(deployment.paths, NEW)
    return deployment


def _migrate(deployment: Deployment, *extra: str, phase: str = "expand") -> int:
    lock = add_lock(deployment.paths, "20261124-000000-ffffffff", {COMPONENT: NEW})
    arguments = [
        "migrate",
        COMPONENT,
        "--environment",
        "production",
        "--version",
        NEW,
        "--phase",
        phase,
        "--lock",
        str(lock),
        *extra,
    ]
    return cli.main(arguments, deployment)


def test_migrate_starts_unit_with_version_phase_and_release_dir(
    deployment: Deployment, tmp_path: Path
) -> None:
    seen: list[str] = []
    original = deployment.run
    drop_in = tmp_path / "run" / "danaco-nexus-2-chat-migrations.service.d" / "90-run.conf"

    def run(command):
        if "start" in command:
            seen.append(drop_in.read_text(encoding="utf-8"))
            assert command[-2:] == ["--wait", "danaco-nexus-2-chat-migrations.service"]
        return original(command)

    deployment.run = run
    deployment.systemd.run = run
    assert _migrate(deployment, phase="data") == 0
    assert seen
    text = seen[0]
    assert f"Environment=NEXUS_VERSION={NEW}" in text
    assert "Environment=NEXUS_MIGRATION_PHASE=data" in text
    assert f"WorkingDirectory={deployment.paths.release_files(COMPONENT, NEW)}" in text
    assert not drop_in.exists()
    assert (tmp_path / "systemd" / "danaco-nexus-2-chat-migrations.service").is_file()


def test_failed_unit_fails_command_and_removes_drop_in(
    deployment: Deployment, commands: FakeCommands, tmp_path: Path
) -> None:
    commands.codes["systemctl"] = 1
    assert _migrate(deployment) == 1
    assert not list((tmp_path / "run").rglob("90-run.conf"))


def test_unknown_phase_is_usage_error(deployment: Deployment) -> None:
    with pytest.raises(SystemExit) as stop:
        _migrate(deployment, phase="drop")
    assert stop.value.code == 2


def test_migrate_refuses_unsigned_release(deployment: Deployment, commands: FakeCommands) -> None:
    commands.codes["cosign"] = 1
    assert _migrate(deployment) == 1
    assert not commands.named("systemctl")


def test_migrate_in_staging_needs_channel_and_event(deployment: Deployment) -> None:
    arguments = ["migrate", COMPONENT, "--environment", "staging", "--version", NEW]
    assert cli.main([*arguments, "--phase", "expand"], deployment) == 1
    set_staging_channel(deployment.paths, NEW)
    accept(deployment.paths, NEW)
    assert cli.main([*arguments, "--phase", "expand"], deployment) == 0


def test_component_without_database_has_no_migration_unit(
    tmp_path: Path, commands: FakeCommands
) -> None:
    deployment = make_deployment(tmp_path, commands)
    add_release(deployment.paths, NEW, "design")
    lock = add_lock(deployment.paths, "20261125-000000-aaaaaaaa", {"design": NEW})
    code = cli.main(
        [
            "migrate",
            "design",
            "--environment",
            "production",
            "--version",
            NEW,
            "--phase",
            "expand",
            "--lock",
            str(lock),
        ],
        deployment,
    )
    assert code == 1


def test_migration_command_accepts_string_and_list(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(
        '[migrations]\ncommand = "alembic upgrade head"\n', encoding="utf-8"
    )
    assert migration_command(tmp_path) == ["alembic", "upgrade", "head"]
    (tmp_path / "nexus-release.toml").write_text(
        '[migrations]\ncommand = ["bin/migrate", "--phase", "x y"]\n', encoding="utf-8"
    )
    assert migration_command(tmp_path) == ["bin/migrate", "--phase", "x y"]


def test_migration_command_rejects_missing_or_empty(tmp_path: Path) -> None:
    with pytest.raises(SwitchError, match="brak sekcji"):
        migration_command(tmp_path)
    (tmp_path / "nexus-release.toml").write_text('[migrations]\ncommand = ""\n', encoding="utf-8")
    with pytest.raises(SwitchError, match="pusty"):
        migration_command(tmp_path)


def test_run_migration_returns_exit_code_of_command(tmp_path: Path) -> None:
    (tmp_path / "nexus-release.toml").write_text(
        f'[migrations]\ncommand = ["{sys.executable}", "-c", "raise SystemExit(7)"]\n',
        encoding="utf-8",
    )
    assert run_migration(tmp_path) == 7
    (tmp_path / "nexus-release.toml").write_text(
        '[migrations]\ncommand = ["/nie/ma/takiego"]\n', encoding="utf-8"
    )
    with pytest.raises(SwitchError, match="nie do uruchomienia"):
        run_migration(tmp_path)


@pytest.mark.skipif(not AVAILABLE, reason="brak programów PostgreSQL 18")
def test_migration_unit_environment_connects_as_migrator_role(tmp_path: Path) -> None:
    """`SELECT current_user` z poleceniem migracji uruchomionym ze zmiennymi jednostki."""
    registry = sandbox_registry(CLUSTERS["przedsionki"])
    env = ENVIRONMENTS["staging"]
    with sandbox_cluster(CLUSTERS["przedsionki"], port=54395) as connection:
        for database in cluster_databases(registry, CLUSTERS["przedsionki"]):
            if (
                database.component == find_component(registry, COMPONENT)["id"]
                and database.environment == env.registry_key
            ):
                create_component_database(connection, database)
        variables = _variables(_unit_text("staging"))
        variables["PGHOST"], variables["PGPORT"] = connection.socket_dir, str(connection.port)
        migrator = variables["PGUSER"]
        release = tmp_path / "files"
        release.mkdir()
        psql = f"{BIN / 'psql'} -X -A -t -c 'SELECT current_user'"
        (release / "nexus-release.toml").write_text(
            f'[migrations]\ncommand = "{psql}"\n', encoding="utf-8"
        )
        result = subprocess.run(
            [sys.executable, "-m", "services.cli", "run-migration", "--release-dir", str(release)],
            env={
                **os.environ,
                **variables,
                "LD_LIBRARY_PATH": str(LIBRARIES),
                "PYTHONPATH": f"{APPS}:{APPS / 'pipeline'}",
            },
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout.strip() == migrator
        assert run_sql(connection, "SELECT 1") == ["1"]


def test_part_migrates_from_its_subdirectory_of_application_release(
    tmp_path: Path, commands: FakeCommands
) -> None:
    deployment = make_deployment(tmp_path, commands)
    add_release(deployment.paths, NEW, "home")
    seen: list[str] = []
    original = deployment.run
    drop_in = tmp_path / "run" / "danaco-nexus-2-identity-migrations.service.d" / "90-run.conf"

    def run(command):
        if "start" in command:
            seen.append(drop_in.read_text(encoding="utf-8"))
        return original(command)

    deployment.run = run
    deployment.systemd.run = run
    lock = add_lock(deployment.paths, "20261124-000000-ffffffff", {"home": NEW})
    arguments = ["migrate", "identity", "--environment", "production", "--version", NEW]
    assert cli.main([*arguments, "--phase", "expand", "--lock", str(lock)], deployment) == 0
    expected = deployment.paths.release_files("home", NEW) / "konta"
    assert f"WorkingDirectory={expected}" in seen[0]
