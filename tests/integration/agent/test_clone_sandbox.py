# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_clone_sandbox.py
# Responsibility:   Implements test_clone_sandbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Klon repozytorium idzie przez piaskownicę: czyste środowisko, sieć przez pośrednika."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from nexus_agent.config import Settings
from nexus_agent.sandbox import bwrap_runtime
from nexus_agent.sandbox.project_command import project_sandbox_command

#: Atrapa ``bwrap``: zapisuje argumenty i środowisko, a zamiast klonu zakłada ``.git`` w katalogu
#: roboczym — sieć i prawdziwy git nie są potrzebne.
FAKE_BWRAP = """#!/usr/bin/env python3
import json, os, pathlib, sys
pathlib.Path(__file__).with_name("call.json").write_text(
    json.dumps({"args": sys.argv[1:], "env": dict(os.environ), "cwd": os.getcwd()})
)
pathlib.Path(".git").mkdir()
pathlib.Path("README.md").write_text("# sklonowane\\n")
"""
CLONE_ARGUMENTS = [
    "git",
    "clone",
    "--no-recurse-submodules",
    "--",
    "https://example.com/zespol/biblioteka.git",
    ".",
]
GIT_ENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "SSH_ASKPASS": "", "LC_ALL": "C.UTF-8"}


def test_repository_clone_in_sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = tmp_path / "bwrap"
    fake.write_text(FAKE_BWRAP, encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setattr(bwrap_runtime, "find_bwrap", lambda: str(fake))
    # Zmienne procesu API, których klon nie może zobaczyć: adres bazy i ścieżki sekretów.
    monkeypatch.setenv("DANACO_NEXUS_2_DATABASE_URL", "postgresql://tajny")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_tajny")
    settings = Settings(data_dir=tmp_path / "data")
    project = tmp_path / "biblioteka"
    project.mkdir()

    command, env, link = project_sandbox_command(
        settings, project, CLONE_ARGUMENTS, extra_env=GIT_ENV
    )
    try:
        if link is not None:
            link.open_()
        result = subprocess.run(
            command, cwd=project, env=env, capture_output=True, text=True, timeout=60, check=False
        )
    finally:
        if link is not None:
            link.close()

    assert result.returncode == 0, result.stderr
    call = json.loads((tmp_path / "call.json").read_text(encoding="utf-8"))
    arguments = call["args"]
    git = arguments[arguments.index("git") :]
    assert "clone" in git and git[-2:] == ["https://example.com/zespol/biblioteka.git", "."]
    assert Path(call["cwd"]).name == "biblioteka"
    assert not [name for name in call["env"] if name.startswith("DANACO_NEXUS_2_")]
    assert "sk_test_tajny" not in json.dumps(call) and "postgresql://tajny" not in json.dumps(call)
    assert call["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert "HTTPS_PROXY" in arguments and "http://127.0.0.1:3128" in arguments

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
