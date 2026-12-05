# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/test_cli.py
# Responsibility:   Implements test_cli.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Polecenie `python -m nexus_releases` na rejestrze próbnym, także w osobnych procesach."""

from __future__ import annotations

import json
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

from conftest import WERSJE as VERSIONS
from nexus_releases.channels import current_version
from nexus_releases.cli import LOCKS_VARIABLE, RELEASES_VARIABLE, main
from nexus_releases.lock import WAIT_VARIABLE
from nexus_releases.storage import Store

PACKAGE_ROOT = str(Path(__file__).resolve().parents[1] / "src")


def run(store: Store, *arguments: str) -> int:
    registry = store.wersje.parents[2]
    return main(["--releases", str(registry), "--locks", str(store.locks), *arguments])


def test_set_rollback_versions_and_prune(
    store: Store, capsys: pytest.CaptureFixture[str]
) -> None:
    for version in VERSIONS[:3]:
        assert run(store, "--component", "identity", "set", "internal", version) == 0
    assert f"internal: {VERSIONS[1]} -> {VERSIONS[2]}" in capsys.readouterr().out

    assert run(store, "--component", "identity", "rollback", "internal") == 0
    assert f"{VERSIONS[2]} -> {VERSIONS[1]}" in capsys.readouterr().out
    assert current_version(store, "internal") == VERSIONS[1]

    assert run(store, "--component", "identity", "versions", "--json") == 0
    rows = {row["version"]: row for row in json.loads(capsys.readouterr().out)}
    assert rows[VERSIONS[1]]["channels"] == ["internal"]
    assert rows[VERSIONS[0]]["rollback_target"] is True

    assert run(store, "--component", "identity", "versions") == 0
    assert f"{VERSIONS[1]}  internal" in capsys.readouterr().out

    assert run(store, "--component", "identity", "prune", "--keep-latest", "1") == 0
    assert "podgląd" in capsys.readouterr().out
    assert (store.wersje / VERSIONS[7]).is_dir()


def test_ecosystem_uses_own_channels(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    version = VERSIONS[0]
    (tmp_path / "releases" / "ecosystem" / version).mkdir(parents=True)
    arguments = ["--releases", str(tmp_path / "releases"), "--locks", str(tmp_path / "b")]
    assert main([*arguments, "--ecosystem", "set", "production", version]) == 0
    assert (tmp_path / "releases" / "ecosystem" / "channels" / "production").is_symlink()
    assert main([*arguments, "--ecosystem", "set", "internal", version]) == 2
    assert "Nieznany kanał" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("arguments", "code"),
    [
        (["--component", "identity", "set", "internal", "20300101-000000-deadbeef"], 1),
        (["--component", "identity", "rollback", "internal"], 1),
        (["--component", "identity", "rollback", "internal", "9"], 2),
        (["--component", "identity", "set", "test", VERSIONS[0]], 2),
        (["--component", "Zly Id", "versions"], 2),
    ],
)
def test_error_exit_codes(
    store: Store, capsys: pytest.CaptureFixture[str], arguments: list[str], code: int
) -> None:
    assert run(store, *arguments) == code
    assert capsys.readouterr().err.strip()


def test_missing_directories_is_usage_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(RELEASES_VARIABLE, raising=False)
    monkeypatch.delenv(LOCKS_VARIABLE, raising=False)
    assert main(["--component", "identity", "versions"]) == 2
    assert RELEASES_VARIABLE in capsys.readouterr().err


def test_directories_from_environment_variables(
    store: Store, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv(RELEASES_VARIABLE, str(store.wersje.parents[2]))
    monkeypatch.setenv(LOCKS_VARIABLE, str(store.locks))
    assert main(["--component", "identity", "versions"]) == 0
    assert VERSIONS[0] in capsys.readouterr().out


def test_missing_target_and_command_exits_with_code_2() -> None:
    with pytest.raises(SystemExit) as output:
        main(["versions"])
    assert output.value.code == 2


HOLDER_PROGRAM = textwrap.dedent(
    """
    import sys, time
    from pathlib import Path
    sys.path.insert(0, sys.argv[1])
    from nexus_releases.lock import Lock
    from nexus_releases.channels import set_channel
    from nexus_releases.storage import component_store
    store = component_store(Path(sys.argv[2]), "identity", Path(sys.argv[3]))
    with Lock(store.lock_path("internal"), 5) as lock:
        set_channel(store, "internal", sys.argv[4], lock=lock)
        print("holding", flush=True)
        time.sleep(4)
    """
)


def test_parallel_set_second_run_exits_with_code_1_after_limit(
    store: Store,
) -> None:
    registry = store.wersje.parents[2]
    first = subprocess.Popen(
        [sys.executable, "-c", HOLDER_PROGRAM, PACKAGE_ROOT, str(registry),
         str(store.locks), VERSIONS[1]],
        stdout=subprocess.PIPE,
        text=True,
    )  # fmt: skip
    try:
        assert first.stdout is not None
        assert first.stdout.readline().strip() == "holding"
        start = time.monotonic()
        second = subprocess.run(
            [sys.executable, "-m", "nexus_releases", "--releases", str(registry),
             "--locks", str(store.locks), "--component", "identity",
             "set", "internal", VERSIONS[2]],
            env={"PYTHONPATH": PACKAGE_ROOT, WAIT_VARIABLE: "1"},
            capture_output=True,
            text=True,
            check=False,
        )  # fmt: skip
        elapsed = time.monotonic() - start
    finally:
        first.wait(timeout=30)
    assert second.returncode == 1
    assert "zajęta dłużej niż 1 s" in second.stderr
    assert 1 <= elapsed < 4
    # Stan kanału to wynik pierwszego przebiegu.
    assert current_version(store, "internal") == VERSIONS[1]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
