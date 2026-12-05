# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/tests/gate/test_package.py
# Responsibility:   Implements test_package.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Dystrybucja pakietu `nexus-releases`."""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_wheel_contains_command_and_files_binding(tmp_path: Path) -> None:
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(tmp_path)],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    wheel = zipfile.ZipFile(next(tmp_path.glob("*.whl")))
    names = set(wheel.namelist())
    assert "nexus_releases/data/tool-versions.toml" in names
    assert "nexus_releases/data/contracts/free-without-ai.json" in names
    assert "nexus_releases/data/repositories.toml" in names
    template = "nexus_releases/data/repository-template/"
    assert not [name for name in names if name.startswith(f"{template}.github/")]
    assert f"{template}apps/README.md.tmpl" in names
    entry_points = next(n for n in names if n.endswith("entry_points.txt"))
    assert "nexus-releases = nexus_releases.cli:main" in wheel.read(entry_points).decode()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
