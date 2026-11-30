# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""`services switch`: kontrole wydania i zamka, przestawienie dowiązania, rotacja, jednostki (krok „Polecenia uslugi przelacz i uslugi migruj, układ aplikacja/srodowiska/<srod>/”)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from services import cli
from services.environments import ENVIRONMENTS
from services.install import Deployment
from switch_fixtures import (
    COMPONENT,
    NEW,
    OLD,
    THIRD,
    FakeCommands,
    accept,
    add_lock,
    add_release,
    make_deployment,
    set_staging_channel,
    unseal,
)


@pytest.fixture
def commands() -> FakeCommands:
    return FakeCommands()


@pytest.fixture
def deployment(tmp_path: Path, commands: FakeCommands) -> Deployment:
    deployment = make_deployment(tmp_path, commands)
    for version in (OLD, NEW, THIRD):
        add_release(deployment.paths, version)
    return deployment


def _run(deployment: Deployment, *arguments: str) -> int:
    return cli.main(["switch", *arguments], deployment)


def _production(deployment: Deployment, version: str, lock: Path) -> int:
    return _run(
        deployment,
        COMPONENT,
        "--environment",
        "production",
        "--version",
        version,
        "--lock",
        str(lock),
    )


def _link(deployment: Deployment, env: str = "production") -> Path:
    return deployment.paths.app_link(ENVIRONMENTS[env], COMPONENT)


def _lock(deployment: Deployment, version: str, name: str = "20261120-120000-aaaaaaaa") -> Path:
    return add_lock(deployment.paths, name, {COMPONENT: version})


def test_unknown_environment_is_usage_error_and_changes_nothing(deployment: Deployment) -> None:
    for name in ("produkcja", "przedsionek", "prod", ""):
        code = _run(deployment, COMPONENT, "--environment", name, "--version", NEW)
        assert code == 2
    assert not _link(deployment).exists()


def test_unknown_component_is_usage_error(deployment: Deployment) -> None:
    code = _run(deployment, "nie-ma", "--environment", "test", "--version", NEW)
    assert code == 2


def test_version_outside_registry_is_refused_and_link_stays(deployment: Deployment) -> None:
    lock = _lock(deployment, OLD)
    assert _production(deployment, OLD, lock) == 0
    missing = "20261201-000000-deadbeef"
    assert (
        _production(deployment, missing, _lock(deployment, missing, "20261201-000000-bbbbbbbb"))
        == 1
    )
    assert _production(deployment, "../x", lock) == 1
    assert _link(deployment).resolve() == deployment.paths.release_files(COMPONENT, OLD)


def test_signature_mismatch_refuses_and_link_stays(
    deployment: Deployment, commands: FakeCommands
) -> None:
    assert _production(deployment, OLD, _lock(deployment, OLD)) == 0
    commands.codes["cosign"] = 1
    assert _production(deployment, NEW, _lock(deployment, NEW, "20261121-000000-cccccccc")) == 1
    assert _link(deployment).resolve() == deployment.paths.release_files(COMPONENT, OLD)


def test_production_version_different_from_lock_is_refused(deployment: Deployment) -> None:
    lock = _lock(deployment, OLD)
    assert _production(deployment, NEW, lock) == 1
    assert not _link(deployment).exists()


def test_production_and_test_require_lock(deployment: Deployment) -> None:
    for env in ("production", "test"):
        assert _run(deployment, COMPONENT, "--environment", env, "--version", NEW) == 1
    assert not _link(deployment).exists()


def test_lock_outside_ecosystem_registry_is_refused(deployment: Deployment, tmp_path: Path) -> None:
    foreign = tmp_path / "components.lock.json"
    foreign.write_text(f'{{"components": {{"chat": {{"version": "{NEW}"}}}}}}', encoding="utf-8")
    assert _production(deployment, NEW, foreign) == 1


def test_lock_without_component_entry_is_refused(deployment: Deployment) -> None:
    lock = add_lock(deployment.paths, "20261122-000000-dddddddd", {"billing": NEW})
    assert _production(deployment, NEW, lock) == 1


def test_valid_switch_sets_link_previous_units_and_calls_doctor(
    deployment: Deployment, commands: FakeCommands, tmp_path: Path
) -> None:
    assert _production(deployment, OLD, _lock(deployment, OLD)) == 0
    assert _production(deployment, NEW, _lock(deployment, NEW, "20261121-000000-cccccccc")) == 0
    paths = deployment.paths
    assert _link(deployment).resolve() == paths.release_files(COMPONENT, NEW)
    previous = paths.previous_dir(ENVIRONMENTS["production"], COMPONENT)
    assert (previous / "1").resolve() == paths.release_files(COMPONENT, OLD)
    systemctl = [call[1:] for call in commands.named("systemctl")]
    assert ["restart", "danaco-nexus-2-chat.target"] in systemctl
    assert ["daemon-reload"] in systemctl
    assert commands.named("nexus-doctor")[-1][1:] == [
        "--environment",
        "production",
        "--component",
        COMPONENT,
    ]
    units = {path.name for path in (tmp_path / "systemd").iterdir()}
    assert units == {"danaco-nexus-2-chat.target", "danaco-nexus-2-chat-migrations.service"}


def test_switch_to_current_version_still_reloads_and_restarts(
    deployment: Deployment, commands: FakeCommands
) -> None:
    lock = _lock(deployment, OLD)
    assert _production(deployment, OLD, lock) == 0
    commands.calls.clear()
    assert _production(deployment, OLD, lock) == 0
    assert ["restart", "danaco-nexus-2-chat.target"] in [
        call[1:] for call in commands.named("systemctl")
    ]
    assert commands.named("nexus-doctor")
    previous = deployment.paths.previous_dir(ENVIRONMENTS["production"], COMPONENT)
    assert [entry.name for entry in previous.iterdir()] == ["bazowy"]


def test_restore_points_keep_twenty_without_repeats_and_the_base(deployment: Deployment) -> None:
    versions = [f"202611{day:02d}-000000-000000{day:02d}" for day in range(1, 24)]
    for version in versions:
        add_release(deployment.paths, version)
        assert _production(deployment, version, _lock(deployment, version, f"e-{version}")) == 0
    previous = deployment.paths.previous_dir(ENVIRONMENTS["production"], COMPONENT)
    names = [(previous / str(n)).readlink().parent.name for n in range(1, 21)]
    assert names == list(reversed(versions[2:22]))
    assert not (previous / "21").exists()
    assert (previous / "bazowy").readlink().parent.name == versions[0]
    # powrót do wersji z listy nie dubluje jej
    assert _production(deployment, versions[5], _lock(deployment, versions[5], "e-again")) == 0
    names = [(previous / str(n)).readlink().parent.name for n in range(1, 21)]
    assert len(set(names)) == 20 and versions[5] not in names


def test_part_of_application_is_not_switched_alone(deployment: Deployment) -> None:
    code = _run(deployment, "identity", "--environment", "staging", "--version", NEW)
    assert code == 2


def test_interrupted_before_rename_keeps_old_version(
    deployment: Deployment, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert _production(deployment, OLD, _lock(deployment, OLD)) == 0
    real_replace = os.replace

    def fail_on_link(source: str | Path, target: str | Path) -> None:
        if Path(target).name == "app":
            raise KeyboardInterrupt
        real_replace(source, target)

    monkeypatch.setattr("nexus_releases.symlinks.os.replace", fail_on_link)
    with pytest.raises(KeyboardInterrupt):
        _production(deployment, NEW, _lock(deployment, NEW, "20261121-000000-cccccccc"))
    monkeypatch.undo()
    assert _link(deployment).resolve() == deployment.paths.release_files(COMPONENT, OLD)
    assert not list(_link(deployment).parent.glob(".app.*"))


def test_tampered_release_files_are_refused(deployment: Deployment) -> None:
    release = deployment.paths.release_versions(COMPONENT) / NEW
    unseal(release)
    (release / "files" / "run.sh").write_text("zmiana\n", encoding="utf-8")
    for entry in (release / "files" / "run.sh", release / "files", release):
        entry.chmod(0o555 if entry.is_dir() else 0o444)
    assert _production(deployment, NEW, _lock(deployment, NEW)) == 1


def test_writable_release_is_refused(deployment: Deployment) -> None:
    release = deployment.paths.release_versions(COMPONENT) / NEW
    release.chmod(0o755)
    assert _production(deployment, NEW, _lock(deployment, NEW)) == 1


def test_release_of_other_owner_is_refused(deployment: Deployment) -> None:
    deployment.trusted_uid = os.getuid() + 1
    assert _production(deployment, NEW, _lock(deployment, NEW)) == 1


def test_red_doctor_fails_command_but_link_is_already_switched(
    deployment: Deployment, commands: FakeCommands
) -> None:
    assert _production(deployment, OLD, _lock(deployment, OLD)) == 0
    commands.codes["nexus-doctor"] = 1
    assert _production(deployment, NEW, _lock(deployment, NEW, "20261121-000000-cccccccc")) == 1
    assert _link(deployment).resolve() == deployment.paths.release_files(COMPONENT, NEW)


def test_staging_requires_channel_and_accepted_event(deployment: Deployment) -> None:
    arguments = (COMPONENT, "--environment", "staging", "--version", NEW)
    assert _run(deployment, *arguments) == 1
    set_staging_channel(deployment.paths, NEW)
    assert _run(deployment, *arguments) == 1
    accept(deployment.paths, NEW)
    assert _run(deployment, *arguments) == 0
    assert _link(deployment, "staging").resolve() == deployment.paths.release_files(COMPONENT, NEW)
    assert _run(deployment, COMPONENT, "--environment", "staging", "--version", OLD) == 1


def test_staging_units_use_staging_suffix(deployment: Deployment, tmp_path: Path) -> None:
    set_staging_channel(deployment.paths, NEW)
    accept(deployment.paths, NEW)
    assert _run(deployment, COMPONENT, "--environment", "staging", "--version", NEW) == 0
    units = {path.name for path in (tmp_path / "systemd").iterdir()}
    assert units == {
        "danaco-nexus-2-chat-staging.target",
        "danaco-nexus-2-chat-migrations-staging.service",
    }


def test_ecosystem_switches_components_in_lock_order_and_deploys_caddy(
    tmp_path: Path, commands: FakeCommands
) -> None:
    deployment = make_deployment(tmp_path, commands)
    for code_id in ("chat", "home"):
        add_release(deployment.paths, NEW, code_id)
    lock = add_lock(deployment.paths, "20261123-000000-eeeeeeee", {"chat": NEW, "home": NEW})
    code = _run(deployment, "--ecosystem", "--environment", "test", "--lock", str(lock), "--caddy")
    assert code == 0
    restarts = [c[2] for c in commands.named("systemctl") if c[1] == "restart"]
    assert restarts == [
        "danaco-nexus-2-chat-test.target",
        "danaco-nexus-2-home-test.target",
        "danaco-nexus-2-identity-test.target",
        "danaco-nexus-2-billing-test.target",
        "danaco-nexus-2-website-test.target",
    ]
    assert commands.named("nexus-platform")[-1][1:] == [
        "caddy",
        "deploy",
        "--environment",
        "test",
    ]


def test_ecosystem_failure_names_components_switched_before(
    tmp_path: Path, commands: FakeCommands, capsys: pytest.CaptureFixture[str]
) -> None:
    deployment = make_deployment(tmp_path, commands)
    add_release(deployment.paths, NEW, "chat")
    lock = add_lock(deployment.paths, "20261123-000000-eeeeeeee", {"chat": NEW, "home": NEW})
    assert _run(deployment, "--ecosystem", "--environment", "test", "--lock", str(lock)) == 1
    assert "przestawione wcześniej: chat" in capsys.readouterr().err


def test_ecosystem_rejects_staging_and_mixed_arguments(deployment: Deployment) -> None:
    assert _run(deployment, "--ecosystem", "--environment", "staging", "--lock", "x") == 2
    assert _run(deployment, COMPONENT, "--ecosystem", "--environment", "test") == 2
    assert _run(deployment, "--environment", "test") == 2


def test_concurrent_switch_waits_for_lock(
    deployment: Deployment, monkeypatch: pytest.MonkeyPatch
) -> None:
    from nexus_releases.lock import Blokada

    monkeypatch.setenv("NEXUS_PROMOTION_WAIT_S", "0")
    held = Blokada(deployment.paths.switch_lock(ENVIRONMENTS["production"], COMPONENT))
    held.zajmij()
    try:
        assert _production(deployment, OLD, _lock(deployment, OLD)) == 1
    finally:
        held.zwolnij()
    assert not _link(deployment).exists()
