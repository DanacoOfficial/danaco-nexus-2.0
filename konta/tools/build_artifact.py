"""Budowa artefaktu składnika identity: koło Pythona pakietu `nexus-identity-api`."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD_STEPS: tuple[tuple[str, ...], ...] = (
    ("uv", "build", "--package", "nexus-identity-api", "--wheel", "--out-dir", "dist/wheels"),
)


def main() -> int:
    for step in BUILD_STEPS:
        completed = subprocess.run(step, cwd=ROOT, check=False)
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
