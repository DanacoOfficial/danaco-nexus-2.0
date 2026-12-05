# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_cli_accounts.py
# Responsibility:   Implements test_cli_accounts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Kilka kont Claude w profilu CLI: wybór, przerwy po limicie i przejście przebiegu
na inne konto."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_agent.db import Message, Run
from nexus_agent.diagnostics import check as diagnostics_check
from nexus_agent.diagnostics import claude as claude_checks
from nexus_agent.engine import accounts
from nexus_agent.engine.cli_constants import ACCOUNT_SWITCH_PROMPT
from nexus_agent.engine.cli_environment import cli_environment, read_oauth_token
from nexus_agent.engine.runner import AgentRunner
from sqlalchemy import select

from support.run_setup import calls, events, prepare

TOKENS = {f"konto-{n}": "sk" + f"-ant-oat01-{str(n) * 70}" for n in (1, 2, 3)}
SAVE_TOKEN = Path(__file__).resolve().parents[3] / "deploy" / "save-token.sh"


@pytest.fixture(autouse=True)
def without_pauses() -> Iterator[None]:
    accounts.clear_pauses()
    yield
    accounts.clear_pauses()


def save_account(profile: Path, names: tuple[str, ...] = ("konto-1", "konto-2", "konto-3")) -> None:
    directory = profile / accounts.ACCOUNTS_DIR
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        (directory / name).write_text(TOKENS[name] + "\n", encoding="utf-8")


# --- wybór kont ---------------------------------------------------------------------------


def test_accounts_in_name_order_without_empty_and_hidden(tmp_path: Path) -> None:
    directory = tmp_path / accounts.ACCOUNTS_DIR
    directory.mkdir()
    for name, content in (
        ("konto-10", "c"),
        ("konto-2", "b\n"),
        ("konto-1", " a \n"),
        ("puste", ""),
    ):
        (directory / name).write_text(content, encoding="utf-8")
    (directory / ".konto-3.nowy").write_text("x", encoding="utf-8")
    (tmp_path / accounts.TOKEN_FILE).write_text("stary", encoding="utf-8")
    assert [(k.name, k.token) for k in accounts.accounts(tmp_path)] == [
        ("konto-1", "a"),
        ("konto-2", "b"),
        ("konto-10", "c"),
    ]


def test_without_accounts_directory_old_token_stays(tmp_path: Path) -> None:
    assert accounts.accounts(tmp_path) == []
    assert read_oauth_token(tmp_path) == ""
    (tmp_path / accounts.TOKEN_FILE).write_text("stary\n", encoding="utf-8")
    assert accounts.accounts(tmp_path) == [accounts.Account(accounts.TOKEN_FILE, "stary")]
    assert read_oauth_token(tmp_path) == "stary"


def test_pause_moves_choice_to_next_account(tmp_path: Path) -> None:
    save_account(tmp_path)
    assert accounts.choose(tmp_path).name == "konto-1"
    accounts.move_away(tmp_path, "konto-1", accounts.LIMIT)
    assert accounts.choose(tmp_path).name == "konto-2"
    assert read_oauth_token(tmp_path) == TOKENS["konto-2"]
    assert accounts.choose(tmp_path, skip={"konto-2"}).name == "konto-3"
    assert accounts.choose(tmp_path, skip={"konto-1", "konto-2", "konto-3"}) is None


def test_when_all_resting_earliest_is_returned(tmp_path: Path) -> None:
    save_account(tmp_path)
    teraz = time.time()
    accounts.move_away(tmp_path, "konto-1", accounts.LOGIN)
    accounts.move_away(tmp_path, "konto-2", accounts.LIMIT, to_moment=teraz + 600)
    accounts.move_away(tmp_path, "konto-3", accounts.LIMIT, to_moment=teraz + 60)
    assert accounts.choose(tmp_path).name == "konto-3"
    # Chwila odnowienia spoza rozsądnego zakresu nie wydłuża przerwy ponad domyślną.
    end = accounts.move_away(tmp_path, "konto-3", accounts.LIMIT, to_moment=teraz + 10**9)
    assert end <= time.time() + accounts.PAUSE_LIMIT_S


def test_error_kind() -> None:
    assert (
        accounts.error_kind("You've hit your session limit · resets 7:50pm (UTC)") == accounts.LIMIT
    )
    assert accounts.error_kind("Failed to authenticate. API Error: 401") == accounts.LOGIN
    assert accounts.error_kind("TypeError: nieoczekiwany błąd") is None


def test_cli_environment_with_token_of_given_account(tmp_path: Path) -> None:
    from nexus_agent.config import Settings

    save_account(tmp_path / "profil")
    settings = Settings(data_dir=tmp_path / "dane", claude_profile_dir=tmp_path / "profil")
    assert cli_environment(settings, tmp_path)["CLAUDE_CODE_OAUTH_TOKEN"] == TOKENS["konto-1"]
    second = accounts.Account("konto-2", TOKENS["konto-2"])
    assert (
        cli_environment(settings, tmp_path, account=second)["CLAUDE_CODE_OAUTH_TOKEN"]
        == TOKENS["konto-2"]
    )


# --- przebieg agenta ----------------------------------------------------------------------


async def test_run_after_limit_moves_to_next_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    save_account(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENS", TOKENS["konto-1"])
    await AgentRunner(settings, database).execute(run_id)

    async with database.session() as session:
        run = await session.get(Run, run_id)
        response = (
            await session.scalars(
                select(Message).where(Message.run_id == run_id, Message.role == "assistant")
            )
        ).all()
    assert run is not None and run.status == "done", run.error if run else None
    recorded_calls = calls(log)
    assert [w["token"] for w in recorded_calls] == [TOKENS["konto-1"], TOKENS["konto-2"]]
    # Druga próba wznawia sesję pierwszej i dostaje polecenie jeszcze raz.
    session_id = recorded_calls[0]["args"][recorded_calls[0]["args"].index("--session-id") + 1]
    assert recorded_calls[1]["args"][recorded_calls[1]["args"].index("--resume") + 1] == session_id
    assert recorded_calls[1]["prompt"].startswith(ACCOUNT_SWITCH_PROMPT)
    assert recorded_calls[1]["prompt"].endswith(recorded_calls[0]["prompt"])
    # Komunikat CLI o limicie nie trafia do rozmowy.
    texts = " ".join(str(m.content) for m in response)
    assert "limit" not in texts and "Gotowe" in texts
    assert (await events(database, run_id))[-1].type == "run.completed"

    # Konto z limitem odpoczywa: następne zadanie zaczyna od razu na drugim.
    from support.run_setup import add_run

    second = await add_run(database, conversation_id, "Jeszcze raz")
    await AgentRunner(settings, database).execute(second)
    assert calls(log)[-1]["token"] == TOKENS["konto-2"]
    assert len(calls(log)) == 3


async def test_login_error_also_switches_account(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    save_account(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_BAD_TOKENS", TOKENS["konto-1"])
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENS", TOKENS["konto-2"])
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "done"
    assert [w["token"] for w in calls(log)] == [
        TOKENS[n] for n in ("konto-1", "konto-2", "konto-3")
    ]


async def test_when_all_accounts_exhausted_run_ends_with_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    save_account(settings.claude_profile_dir)
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENS", ",".join(TOKENS.values()))
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed"
    # Użytkownik nie dowiaduje się o kontach silnika ani ich limitach.
    assert "przeciążona" in run.error and "limit" not in run.error
    assert len(calls(log)) == 3


async def test_single_account_without_directory_does_not_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, database, _conversation_id, run_id, _file_id, log = await prepare(
        tmp_path, monkeypatch, "limit"
    )
    monkeypatch.setenv("FAKE_CLAUDE_LIMIT_TOKENS", "token-testowy")
    await AgentRunner(settings, database).execute(run_id)
    async with database.session() as session:
        run = await session.get(Run, run_id)
    assert run is not None and run.status == "failed"
    assert [w["token"] for w in calls(log)] == ["token-testowy"]


# --- doctor ---------------------------------------------------------------------------------


def test_doctor_checks_every_account(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from nexus_agent.config import Settings

    save_account(tmp_path / "profil")
    (tmp_path / "profil" / accounts.ACCOUNTS_DIR / "konto-4").write_text(
        "zly-token", encoding="utf-8"
    )
    settings = Settings(
        data_dir=tmp_path / "dane",
        claude_profile_dir=tmp_path / "profil",
        claude_bin=sys.executable,
    )

    def fake_run(
        command: list[str], timeout: float, env: dict[str, str] | None = None, **_: object
    ):
        token = (env or {}).get("CLAUDE_CODE_OAUTH_TOKEN", "")
        if token == TOKENS["konto-2"]:
            output = '{"is_error": true, "result": "You\'ve hit your session limit"}'
        elif token == "zly-token":
            output = '{"is_error": true, "result": "Failed to authenticate"}'
        else:
            output = '{"is_error": false, "result": "OK"}'
        return subprocess.CompletedProcess(command, 0, output, "")

    monkeypatch.setattr(diagnostics_check, "run_program", fake_run)
    tokens = {c.name: c.ok for c in claude_checks.check_claude_cli(settings)}
    assert tokens == {
        "claude cli": True,
        "token konto-1": True,
        "token konto-2": True,
        "token konto-3": True,
        "token konto-4": False,
    }
    online = {c.name: c for c in claude_checks.check_claude_online(settings)}
    assert [n for n, c in online.items() if c.ok] == [
        "claude online konto-1",
        "claude online konto-3",
    ]
    assert "limit" in online["claude online konto-2"].detail
    assert "--account konto-4" in online["claude online konto-4"].detail


# --- save-token.sh ----------------------------------------------------------------------


@pytest.mark.skipif(sys.platform == "win32", reason="skrypt bash")
@pytest.mark.parametrize("account", ["konto-2", ""])
def test_save_token_to_account(tmp_path: Path, account: str) -> None:
    profile = tmp_path / "profil"
    env = {
        **os.environ,
        "DANACO_NEXUS_2_SERVICE_USER": subprocess.run(
            ["id", "-un"], capture_output=True, text=True
        ).stdout.strip(),
        "DANACO_NEXUS_2_CLAUDE_PROFILE_DIR": str(profile),
    }
    result = subprocess.run(
        ["bash", str(SAVE_TOKEN), *(["--account", account] if account else [])],
        input=TOKENS["konto-2"][:40] + "\n" + TOKENS["konto-2"][40:] + "\n\n",
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    target = profile / accounts.ACCOUNTS_DIR / account if account else profile / accounts.TOKEN_FILE
    assert target.read_text(encoding="utf-8").strip() == TOKENS["konto-2"]
    assert oct(target.stat().st_mode & 0o777) == "0o600"
    assert TOKENS["konto-2"] not in result.stdout + result.stderr
    assert sorted(p.name for p in target.parent.iterdir()) == [target.name]


def test_save_token_rejects_bad_account_name(tmp_path: Path) -> None:
    env = {
        **os.environ,
        "DANACO_NEXUS_2_SERVICE_USER": subprocess.run(
            ["id", "-un"], capture_output=True, text=True
        ).stdout.strip(),
        "DANACO_NEXUS_2_CLAUDE_PROFILE_DIR": str(tmp_path),
    }
    result = subprocess.run(
        ["bash", str(SAVE_TOKEN), "--account", "../zle"],
        input="",
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 1 and not any(tmp_path.iterdir())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
