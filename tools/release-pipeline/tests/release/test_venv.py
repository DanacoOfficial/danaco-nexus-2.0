# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/release/test_venv.py
# Responsibility:   Implements test_venv.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`.venv` z blokady: zgodność i budowa offline."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from nexus_releases.errors import ReleaseError
from nexus_releases.venv import (
    build_venv,
    check_conformance,
    installed_versions,
    locked_versions,
)


def _venv(files: Path, packages: dict[str, str], pins: str) -> None:
    (files / "requirements.lock").write_text(pins)
    site = files / ".venv" / "lib" / "python3.12" / "site-packages"
    for name, version in packages.items():
        (site / f"{name}-{version}.dist-info").mkdir(parents=True)


def test_venv_conformance(tmp_path: Path) -> None:
    pins = "fastapi==0.130.0 \\\n    --hash=sha256:aa\nPyYAML==6.0.2\\\n --hash=sha256:bb\n"
    _venv(tmp_path, {"fastapi": "0.130.0", "pyyaml": "6.0.2"}, pins)
    assert locked_versions(tmp_path / "requirements.lock") == {
        "fastapi": "0.130.0",
        "pyyaml": "6.0.2",
    }
    assert installed_versions(tmp_path / ".venv") == {"fastapi": "0.130.0", "pyyaml": "6.0.2"}
    check_conformance(tmp_path)


@pytest.mark.parametrize(
    ("installed", "fragment"),
    [
        ({"fastapi": "0.130.0"}, "brakuje ['pyyaml']"),
        ({"fastapi": "0.130.0", "pyyaml": "6.0.2", "extra": "1"}, "nadmiarowe ['extra']"),
        ({"fastapi": "0.1", "pyyaml": "6.0.2"}, "inne wersje ['fastapi']"),
    ],
)
def test_venv_conformance_detects_differences(
    tmp_path: Path, installed: dict, fragment: str
) -> None:
    _venv(tmp_path, installed, "fastapi==0.130.0\npyyaml==6.0.2\n")
    with pytest.raises(ReleaseError, match=re.escape(fragment)):
        check_conformance(tmp_path)


def test_build_venv_installs_locked_wheel_offline(tmp_path: Path) -> None:
    wheel_source = tmp_path / "proj"
    (wheel_source / "probny").mkdir(parents=True)
    (wheel_source / "probny" / "__init__.py").write_text("WERSJA = 1\n")
    (wheel_source / "pyproject.toml").write_text(
        '[project]\nname = "probny"\nversion = "1.0.0"\n'
        '[build-system]\nrequires = ["hatchling"]\nbuild-backend = "hatchling.build"\n'
    )
    built = subprocess.run(
        [
            "uv",
            "build",
            "--wheel",
            "--offline",
            "--out-dir",
            str(tmp_path / "dist"),
            str(wheel_source),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if built.returncode != 0:
        pytest.skip(f"brak hatchling w pamięci podręcznej uv: {built.stderr[-200:]}")
    wheel = next((tmp_path / "dist").glob("*.whl"))
    digest = subprocess.run(["sha256sum", str(wheel)], capture_output=True, text=True, check=True)
    files = tmp_path / "files"
    files.mkdir()
    (files / "requirements.lock").write_text(
        f"--no-index\n--find-links {wheel.parent}\n"
        f"probny==1.0.0 \\\n    --hash=sha256:{digest.stdout.split()[0]}\n"
    )
    build_venv(files, "3.12")
    assert installed_versions(files / ".venv") == {"probny": "1.0.0"}
    run = subprocess.run(
        [str(files / ".venv" / "bin" / "python"), "-c", "import probny; print(probny.WERSJA)"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert run.stdout.strip() == "1"

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
