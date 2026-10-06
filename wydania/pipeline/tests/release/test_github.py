"""Klient `gh api` i rozpoznanie scalonego PR."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from nexus_releases.errors import BladWydania
from nexus_releases.github import GhCommandClient, merged_pull_request

from .helpers import FakeGithub


def _fake_gh(directory: Path, body: str) -> Path:
    program = directory / "gh"
    program.write_text(f"#!/bin/sh\n{body}\n")
    program.chmod(0o755)
    return program


def test_gh_client_passes_token_only_in_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = tmp_path / "token"
    token.write_text("tajny-token\n")
    _fake_gh(
        tmp_path,
        'echo "[{\\"number\\": 7, \\"merged_at\\": \\"x\\", \\"base\\": {\\"ref\\": \\"main\\"}}]"'
        '; test "$GH_TOKEN" = tajny-token || exit 3',
    )
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    client = GhCommandClient(token)
    assert merged_pull_request(client, "DanacoGroup/nexus-x", "a" * 40) == 7


def test_gh_client_reports_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    token = tmp_path / "token"
    token.write_text("t")
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    _fake_gh(tmp_path, "echo błąd >&2; exit 1")
    with pytest.raises(BladWydania, match="kod 1"):
        GhCommandClient(token).commit_pull_requests("r/x", "c")
    _fake_gh(tmp_path, "echo nie-json")
    with pytest.raises(BladWydania, match="niepoprawny JSON"):
        GhCommandClient(token).commit_pull_requests("r/x", "c")
    _fake_gh(tmp_path, "echo '{}'")
    with pytest.raises(BladWydania, match="oczekiwano listy"):
        GhCommandClient(token).commit_pull_requests("r/x", "c")
    with pytest.raises(BladWydania, match="Brak odczytu tokenu"):
        GhCommandClient(tmp_path / "brak").commit_pull_requests("r/x", "c")


def test_unmerged_or_other_base_pull_request_is_ignored() -> None:
    class Client:
        def commit_pull_requests(self, repository: str, commit: str) -> list[dict[str, Any]]:
            return [
                {"number": 1, "merged_at": None, "base": {"ref": "main"}},
                {"number": 2, "merged_at": "x", "base": {"ref": "inna"}},
            ]

    assert merged_pull_request(Client(), "r", "c") is None
    assert merged_pull_request(FakeGithub(5), "r", "c") == 5
