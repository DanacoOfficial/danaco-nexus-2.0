# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/local_runner.py
# Responsibility:   Implements local_runner.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Lokalne uruchamianie ffmpeg w testach; usługa zleca zadania do nexus-agent."""

import subprocess
from pathlib import Path

from .ffmpeg.commands import FfmpegCommand

STDERR_TAIL_CHARS = 4000


class CommandFailed(RuntimeError):
    """Program zakończył się kodem różnym od zera."""

    def __init__(self, returncode: int, stderr: str) -> None:
        super().__init__(f"ffmpeg zakończył się kodem {returncode}: {stderr[-STDERR_TAIL_CHARS:]}")
        self.returncode = returncode
        self.stderr = stderr


class LocalRunner:
    def __init__(self, workdir: Path, executable: str = "ffmpeg") -> None:
        self.workdir = workdir
        self.executable = executable

    def __call__(self, command: FfmpegCommand) -> str:
        for name, content in command.files.items():
            (self.workdir / name).write_text(content, encoding="utf-8")
        # Argumenty składa kod biblioteki z zaufanych pól planu, bez powłoki.
        result = subprocess.run(
            [self.executable, *command.arguments],
            cwd=self.workdir,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if result.returncode != 0:
            raise CommandFailed(result.returncode, result.stderr)
        return result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
