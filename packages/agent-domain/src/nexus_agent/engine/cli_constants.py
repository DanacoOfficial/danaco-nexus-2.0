# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/cli_constants.py
# Responsibility:   Implements cli_constants.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Stałe silnika agenta: narzędzia CLI, limity czasu, wzorce błędów i teksty poleceń."""

from __future__ import annotations

from pathlib import Path

from nexus_agent.engine import accounts

MCP_SERVER_NAME = "nexus"


MCP_PREFIX = f"mcp__{MCP_SERVER_NAME}__"


# Biała lista: narzędzia Nexusa i ToolSearch (definicje MCP mogą być odraczane).
ALLOWED_TOOLS = [f"mcp__{MCP_SERVER_NAME}", "ToolSearch"]


AGENT_TOOLS = frozenset({"Agent", "Task"})


AGENT_CALL_NAME = "podagent"


SUBAGENT_TYPE = "pomocnik"


#: Reguły narzędzia Agent: podagent nie zmienia modelu i nie żąda izolacji (worktree, zdalnej).
AGENT_DENY = ["Agent(model:*)", "Agent(isolation:*)"]


#: Granica cache w instrukcji systemowej (CLI ≥ 2.1.275): tekst nad nią jest wspólny dla rozmów,
#: pod nią — zależny od konta i trybu.
BOUNDARY_MARKER = "__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__"


WEB_TOOLS = ["WebSearch", "WebFetch"]


#: Ustawienia CLI wyłącznie z wiersza poleceń, nie z plików. Domyślnie CLI czyta ``settings.json``
#: i ``CLAUDE.md`` z profilu (wspólnego dla kont i zapisywalnego z piaskownicy trybu Kod) oraz
#: z ``.claude`` projektu klienta: ``env.ANTHROPIC_BASE_URL`` wysyła wtedy token subskrypcji
#: pod dowolny adres, ``hooks`` wykonują polecenia (także w wywołaniach CLI poza piaskownicą),
#: a ``CLAUDE.md`` dopisuje treść do cudzych rozmów.
WITHOUT_SETTINGS_FROM_FILE = ("--setting-sources", "")


CODE_TOOLS = ["Read", "Write", "Edit", "Glob", "Grep", "Bash"]


# Narzędzia pomocnicze CLI niewidoczne w interfejsie.
HIDDEN_TOOLS = frozenset({"ToolSearch", "TodoWrite"})


# Narzędzia wbudowane CLI jawnie zakazane (poza włączonymi dla trybu rozmowy).
DISALLOWED_TOOLS = [
    "Bash",
    "PowerShell",
    "Read",
    "Write",
    "Edit",
    "MultiEdit",
    "NotebookEdit",
    "Glob",
    "Grep",
    "LS",
    "WebSearch",
    "WebFetch",
    "Task",
    "Agent",
    "Skill",
    "Workflow",
    "TodoWrite",
    "AskUserQuestion",
    "EnterPlanMode",
    "ExitPlanMode",
    "EnterWorktree",
    "ExitWorktree",
    "Monitor",
    "CronCreate",
    "CronDelete",
    "RemoteTrigger",
]


# Tryb code: polecenia sieciowe i podnoszenie uprawnień zablokowane regułami CLI
# (dodatkowo do instrukcji trybu; to ograniczenie „w dobrej wierze”, nie piaskownica).
CODE_BASH_DENY = [
    f"Bash({command} *)"
    for command in (
        "sudo",
        "su",
        "doas",
        "pkexec",
        "curl",
        "wget",
        "ssh",
        "scp",
        "sftp",
        "rsync",
        "nc",
        "ncat",
        "socat",
        "telnet",
        "git push",
        "git fetch",
        "git pull",
        "git remote",
        "npm publish",
        "systemctl",
    )
]


MODES = ("chat", "research", "code", "site")


MODES_DIR = Path(__file__).with_name("modes")


LIMIT_PATTERNS = accounts.LIMIT_PATTERNS


AUTH_PATTERNS = accounts.AUTH_PATTERNS


TEXT_FLUSH_SECONDS = 0.15


CANCEL_POLL_SECONDS = 1.0


#: Jak często proces roboczy zagląda po dopiski do trwającego zadania.
FOLLOW_UPS_EVERY_S = 1.0


#: Po wyniku tury, bez pracy w tle i bez oczekujących dopisków CLI nie zacznie już sam
#: kolejnej tury; po tylu sekundach ciszy wejście zostaje zamknięte awaryjnie.
SILENCE_AFTER_RESULT_S = 60.0


#: Stała zawiera treść dla przebiegu, który wrócił do kolejki po restarcie procesu roboczego: CLI
#: wznawia
#: tę samą sesję i ma dokończyć pracę, a nie zaczynać zadania od nowa.
#: Druga stała zawiera treść dla przebiegu przeniesionego na inne konto Claude po limicie albo
#: błędzie logowania.
#: Sesja jest ta sama, więc model ma kontekst; polecenie powtarzamy na wypadek, gdyby
#: poprzednia próba padła, zanim trafiło do zapisu sesji.
ACCOUNT_SWITCH_PROMPT = (
    "Poprzednia próba wykonania tego zadania została przerwana po stronie serwera, zanim "
    "skończyłeś. Jeśli już zacząłeś pracę, kontynuuj od miejsca, w którym przerwałeś, i nie "
    "powtarzaj zrobionych kroków. Polecenie, nad którym pracujesz:\n\n"
)


RESUME_PROMPT = (
    "Twoja praca nad tym zadaniem została przerwana restartem serwera. Kontynuuj od miejsca, "
    "w którym przerwałeś; nie zaczynaj od nowa. Polecenia i procesy uruchomione w tle zostały "
    "zatrzymane — jeśli są jeszcze potrzebne, uruchom je ponownie."
)


TERMINATE_GRACE_SECONDS = 5.0


#: Ile CLI ma na zakończenie tury po żądaniu ``interrupt`` i na wyjście po zamknięciu wejścia.
INTERRUPTION_S = 10.0


STREAM_LINE_LIMIT = 256 * 1024 * 1024


STDERR_TAIL_LINES = 40


HISTORY_DIGEST_MESSAGES = 16


HISTORY_DIGEST_CHARS = 1500


BUILTIN_RESULT_CHARS = 4000


RATE_LIMIT_KEY = "claude.limity"


RATE_LIMIT_WARN = 0.9


BACKGROUND_AGENT_MARKER = "async agent launched"


VOICE_INSTRUCTION = (
    "[Rozmowa głosowa: użytkownik mówi, a Twoja odpowiedź zostanie przeczytana na głos. "
    "Odpowiadaj naturalnie i zwięźle, pełnymi zdaniami, bez Markdown, list, tabel i adresów. "
    "Zadania na plikach wykonuj jak zwykle; o wynikach powiedz krótko, pliki pojawią się na \
ekranie.]"
)


AGENT_STATUS = {
    "completed": "done",
    "success": "done",
    "done": "done",
    "failed": "error",
    "error": "error",
    "killed": "cancelled",
    "stopped": "cancelled",
    "cancelled": "cancelled",
}


#: Granica długości opisów narzędzi i instrukcji serwerów MCP w CLI (domyślnie 2048 znaków).
#: Instrukcja
#: serwera narzędzi niesie drzewo dziedzin programów; ucięta na domyślnej granicy gubiła dziedziny
#: z końca listy (model widział 8 z 15).
MCP_DESCRIPTION_LIMIT = 16_000

#: Wejście jako strumień wiadomości: pierwsza otwiera zadanie, kolejne to dopiski z czasu pracy
#: (``engine.follow_ups``); echo mówi, kiedy agent je odebrał.
STREAM_FLAGS = (
    "-p",
    "--input-format",
    "stream-json",
    "--replay-user-messages",
    "--output-format",
    "stream-json",
    "--verbose",
    "--include-partial-messages",
    "--include-hook-events",
)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
