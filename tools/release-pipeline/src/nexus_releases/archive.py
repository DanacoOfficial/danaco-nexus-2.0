# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/archive.py
# Responsibility:   Implements archive.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Archiwum artefaktu (`tar` + `zstd`): deterministyczne pakowanie i bezpieczne rozpakowanie."""

from __future__ import annotations

import subprocess
import tarfile
from pathlib import Path

from .errors import ReleaseError
from .gate.run import run_command

ZSTD_LEVEL = "-19"
PACK_TIMEOUT_S = 1800


def pack(directory: Path, target: Path, commit_time: int) -> None:
    """`tar --sort=name --mtime=@<czas commita> --owner=0 --group=0` i `zstd -19`.

    Te same pliki i ten sam czas commita dają to samo archiwum bajt w bajt.
    """
    tar_file = target.with_name(target.name + ".tar")
    packed = run_command(
        [
            "tar",
            "--sort=name",
            f"--mtime=@{commit_time}",
            "--owner=0",
            "--group=0",
            "--numeric-owner",
            "-cf",
            str(tar_file),
            "-C",
            str(directory),
            ".",
        ],
        directory,
        limit_s=PACK_TIMEOUT_S,
    )
    if not packed.ok:
        raise ReleaseError(f"tar (kod {packed.code}): {packed.output.strip()[-300:]}")
    try:
        compressed = run_command(
            ["zstd", ZSTD_LEVEL, "-T0", "-q", "-f", "-o", str(target), str(tar_file)],
            directory,
            limit_s=PACK_TIMEOUT_S,
        )
    finally:
        tar_file.unlink(missing_ok=True)
    if not compressed.ok:
        raise ReleaseError(f"zstd (kod {compressed.code}): {compressed.output.strip()[-300:]}")


def unpack(archive: Path, directory: Path) -> None:
    """Rozpakowuje archiwum filtrem `data`: bez ścieżek bezwzględnych, `..` i dowiązań na zewnątrz."""
    directory.mkdir(parents=True, exist_ok=True)
    with subprocess.Popen(  # noqa: S603
        ["zstd", "-dc", str(archive)],  # noqa: S607
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ) as decompressor:
        try:
            with tarfile.open(fileobj=decompressor.stdout, mode="r|") as tar:
                tar.extractall(directory, filter="data")
        except (tarfile.TarError, OSError) as error:
            decompressor.kill()
            raise ReleaseError(
                f"Archiwum {archive.name} nie daje się rozpakować: {error}"
            ) from error
        error_output = decompressor.stderr.read() if decompressor.stderr else b""
    if decompressor.returncode != 0:
        raise ReleaseError(
            f"zstd -d (kod {decompressor.returncode}): {error_output.decode(errors='replace')[-300:]}"
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
