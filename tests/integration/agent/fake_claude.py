# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/fake_claude.py
# Responsibility:   Implements fake_claude.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Atrapa Claude Code CLI dla testów (``claude -p --output-format stream-json``).

Wypisuje zdarzenia w formacie CLI i – w scenariuszu ``tool`` – naprawdę
uruchamia serwer MCP z ``--mcp-config`` oraz wywołuje przez niego narzędzie
``create_archive`` dla pierwszego ``file_id`` z treści zadania (narzędzie widoczne dla agenta,
oddaje plik).

Scenariusz ``agents`` odtwarza strumień z podagentami (zdarzenia z
``parent_tool_use_id``, podagent w tle z ``task_notification``, dwie tury
i dwa wyniki), a podagent wywołuje narzędzie przez prawdziwy serwer MCP.

Wejście jak w prawdziwym CLI z ``--input-format stream-json``: pierwsza wiadomość to
treść zadania, kolejne to dopiski z czasu pracy. Atrapa oddaje ich echo
(``--replay-user-messages``); po wyniku czeka na następne wiadomości aż do końca wejścia
i każdą obsługuje nową turą. Scenariusz ``follow_up`` w połowie pracy czeka do
``FAKE_CLAUDE_SLEEP`` sekund na dopisek i wplata go w bieżącą turę.

Sterowanie zmiennymi: ``FAKE_CLAUDE_SCENARIO`` (``tool``, ``agents``, ``text``,
``sleep``, ``auth``, ``hang``, ``usage``, ``background``, ``crash``, ``follow_up``, ``limit``,
``guest_browser``), ``FAKE_CLAUDE_SLEEP`` (sekundy dla ``sleep`` i ``follow_up``)
i ``FAKE_CLAUDE_LOG`` (plik JSONL z argumentami wywołań).

Scenariusz ``limit``: konto, którego token jest na liście ``FAKE_CLAUDE_LIMIT_TOKENS`` (po
przecinku), odpowiada jak CLI po wyczerpaniu limitu (syntetyczna odpowiedź i wynik z błędem);
``FAKE_CLAUDE_BAD_TOKENS`` — jak po odrzuceniu tokenu. Pozostałe konta pracują jak w ``text``.
Jak prawdziwe CLI atrapa zapisuje sesję w
``<CLAUDE_CONFIG_DIR>/projects/<CLAUDE_CODE_PROJECT_DIR_NAME>/<id>.jsonl``.

Scenariusz ``hang`` obsługuje żądanie sterujące ``interrupt`` na wejściu jak prawdziwe CLI:
odpowiada ``control_response``, kończy turę wynikiem ``error_during_execution`` i wychodzi po
zamknięciu wejścia (``FAKE_CLAUDE_NO_INTERRUPT=1`` — ignoruje żądanie, jak stare CLI).
"""

from __future__ import annotations

import json
import os
import sys

from fake_claude_events import (
    FLAG_FILES,
    MCP_PREFIX,
    Input,
    assistant,
    content,
    echo,
    option,
    out,
    read,
    result,
    text_block,
)
from fake_claude_scenarios import SCENARIOS, Session


def _write_invocation_log(args: list[str], prompt: str) -> None:
    """Dopisuje wywołanie do pliku ``FAKE_CLAUDE_LOG`` (argumenty, środowisko i treść plików z
    flag)."""
    log = os.environ.get("FAKE_CLAUDE_LOG")
    if not log:
        return
    environment = {
        k: v
        for k, v in os.environ.items()
        if k.startswith(("CLAUDE_", "DISABLE_")) and k != "CLAUDE_CODE_OAUTH_TOKEN"
    }
    record = {
        "args": args,
        "prompt": prompt,
        "token": os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", ""),
        "api_key_present": "ANTHROPIC_API_KEY" in os.environ,
        "config_dir": os.environ.get("CLAUDE_CONFIG_DIR", ""),
        "cwd": os.getcwd(),
        "git_author": os.environ.get("GIT_AUTHOR_NAME", ""),
        "project_dir_name": os.environ.get("CLAUDE_CODE_PROJECT_DIR_NAME", ""),
        "environment": environment,
        # Treść plików z flag runnera — katalog zadania znika po przebiegu.
        "files": {flag: read(option(args, flag)) for flag in FLAG_FILES if flag in args},
    }
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")


def main() -> int:
    args = sys.argv[1:]
    input_ = Input()
    first = input_.row()
    prompt = content(first) if first else ""
    _write_invocation_log(args, prompt)
    session = option(args, "--session-id") or option(args, "--resume")
    scenario = os.environ.get("FAKE_CLAUDE_SCENARIO", "tool")
    if scenario == "crash":
        sys.stderr.write("TypeError: nieoczekiwany błąd\n")
        return 1
    out(
        {
            "type": "system",
            "subtype": "init",
            "session_id": session,
            "model": option(args, "--model"),
            "tools": [f"{MCP_PREFIX}create_archive", "ToolSearch"],
            "mcp_servers": [{"name": "nexus", "status": "connected"}],
        }
    )
    echo(args, session, prompt)
    handler = SCENARIOS.get(scenario)
    if handler is not None:
        code = handler(Session(args, session, prompt, input_))
        if code is not None:
            return code
    text_block(session, 0, "Gotowe – plik PNG jest do pobrania.")
    assistant(session, [{"type": "text", "text": "Gotowe – plik PNG jest do pobrania."}])
    result(session)
    # Jak prawdziwe CLI: po wyniku kolejne wiadomości z wejścia otwierają nowe tury.
    while (row := input_.row()) is not None:
        text = content(row)
        echo(args, session, text)
        text_block(session, 0, f"Po wyniku: {text}")
        assistant(session, [{"type": "text", "text": f"Po wyniku: {text}"}])
        result(session)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
