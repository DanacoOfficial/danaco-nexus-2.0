"""Dystrybucja pakietu `nexus-releases` i wspólny przepływ `gate.yml`."""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

from .conftest import check_notes, check_result

ROOT = Path(__file__).resolve().parents[4]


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
    assert f"{template}.github/workflows/gate.yml.tmpl" in names
    assert f"{template}apps/README.md.tmpl" in names
    entry_points = next(n for n in names if n.endswith("entry_points.txt"))
    assert "nexus-releases = nexus_releases.cli:main" in wheel.read(entry_points).decode()


def test_shared_workflow_passes_actionlint_and_zizmor(create_repository, run_checks) -> None:
    files = {
        ".github/workflows/gate.yml": (ROOT / ".github/workflows/gate.yml").read_text(
            encoding="utf-8"
        ),
        ".github/actionlint.yaml": (ROOT / ".github/actionlint.yaml").read_text(encoding="utf-8"),
    }
    report = run_checks(create_repository(files, ["shell"]), 15)
    assert check_result(report, 15) == "green", check_notes(report, 15)
