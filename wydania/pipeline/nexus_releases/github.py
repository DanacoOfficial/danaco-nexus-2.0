"""Zapytania do GitHuba przez `gh api` tokenem tylko do odczytu (kontrola scalonego PR)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Protocol

from .errors import BladWydania
from .gate.run import run_command

TOKEN_FILE_VARIABLE = "NEXUS_GITHUB_READ_TOKEN_FILE"  # noqa: S105  nazwa zmiennej, nie wartość
DEFAULT_TOKEN_FILE = Path("/etc/danaco/nexus-home/pipeline/secrets/github-read.token")
API_TIMEOUT_S = 60


class GithubClient(Protocol):
    def commit_pull_requests(self, repository: str, commit: str) -> list[dict[str, Any]]:
        """Pull requesty powiązane z commitem (`repos/<repo>/commits/<commit>/pulls`)."""


class GhCommandClient:
    """Klient wołający `gh api`; token z pliku trafia wyłącznie do środowiska procesu `gh`."""

    def __init__(self, token_file: Path | None = None) -> None:
        self._token_file = token_file or Path(
            os.environ.get(TOKEN_FILE_VARIABLE, str(DEFAULT_TOKEN_FILE))
        )

    def _environment(self) -> dict[str, str]:
        try:
            token = self._token_file.read_text(encoding="utf-8").strip()
        except OSError as error:
            raise BladWydania(
                f"Brak odczytu tokenu GitHuba ({self._token_file}): {error}"
            ) from error
        return {"GH_TOKEN": token, "GH_PROMPT_DISABLED": "1"}

    def commit_pull_requests(self, repository: str, commit: str) -> list[dict[str, Any]]:
        result = run_command(
            ["gh", "api", f"repos/{repository}/commits/{commit}/pulls"],
            Path.cwd(),
            limit_s=API_TIMEOUT_S,
            env=self._environment(),
        )
        if not result.ok:
            raise BladWydania(f"gh api (kod {result.code}): {result.output.strip()[-300:]}")
        try:
            pulls = json.loads(result.output)
        except json.JSONDecodeError as error:
            raise BladWydania(f"gh api zwróciło niepoprawny JSON: {error}") from error
        if not isinstance(pulls, list):
            raise BladWydania("gh api: oczekiwano listy pull requestów.")
        return pulls


def merged_pull_request(
    client: GithubClient, repository: str, commit: str, base: str = "main"
) -> int | None:
    """Numer PR scalonego do `base` z tym commitem; `None`, gdy commit nie pochodzi ze scalonego PR."""
    for pull in client.commit_pull_requests(repository, commit):
        if pull.get("merged_at") and (pull.get("base") or {}).get("ref") == base:
            return int(pull["number"])
    return None
