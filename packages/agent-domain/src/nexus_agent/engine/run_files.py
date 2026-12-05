# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_files.py
# Responsibility:   Implements run_files.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Pliki przebiegu CLI: instrukcje, ustawienia, hooki i konfiguracja serwera MCP."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus_agent.config import Settings
from nexus_agent.engine.cli_constants import (
    AGENT_CALL_NAME,
    AGENT_TOOLS,
    BOUNDARY_MARKER,
    CODE_TOOLS,
    MCP_PREFIX,
    MCP_SERVER_NAME,
    MODES,
    MODES_DIR,
    SUBAGENT_TYPE,
    WEB_TOOLS,
)
from nexus_agent.engine.cli_environment import (
    cli_config_directory,
    cli_settings,
    config_profile,
)
from nexus_agent.engine.code_workspaces import (
    PROJECT_DIRECTORY_VARIABLE,
)
from nexus_agent.engine.prompt import instructions_parts
from nexus_agent.engine.prompt_sections import SUBAGENT_PROMPT
from nexus_agent.engine.run_errors import RunOptions
from nexus_agent.engine.run_usage import remove_tree
from nexus_agent.sandbox import bwrap_secrets

logger = logging.getLogger(__name__)


def tool_display_name(name: str) -> str:
    """Funkcja zwraca nazwę narzędzia w interfejsie: bez prefiksu MCP, podagent jako
    ``podagent``."""
    if name in AGENT_TOOLS:
        return AGENT_CALL_NAME
    return name.removeprefix(MCP_PREFIX)


def conversation_mode(meta: dict[str, Any] | None) -> str:
    """Funkcja zwraca tryb rozmowy z ``Conversation.meta`` (nieznany daje ``chat``)."""
    mode = (meta or {}).get("mode")
    return mode if isinstance(mode, str) and mode in MODES else "chat"


def mode_instruction(mode: str) -> str:
    """Instrukcja trybu z ``modes/<mode>.md`` (pusta, gdy pliku nie ma)."""
    if mode not in MODES:
        return ""
    try:
        return (MODES_DIR / f"{mode}.md").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def run_timeout_minutes(settings: Settings, mode: str, guest: bool = False) -> int:
    """Limit czasu zadania: tryb badań ma dłuższy, konto próbne (``gosc``) — krótszy,
    gdy ustawiony."""
    if mode == "research":
        general = max(settings.run_timeout_minutes, settings.run_timeout_research_minutes)
        for_guest = settings.guest_run_timeout_research_minutes
    else:
        general = settings.run_timeout_minutes
        for_guest = settings.guest_run_timeout_minutes
    return min(general, for_guest) if guest and for_guest > 0 else general


def text_file(path: Path, *, without_comment: bool = False) -> str:
    """Treść pliku instrukcji (pusta, gdy go nie ma); komentarze HTML można wyciąć jak
    w CLAUDE.md."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return ""
    if without_comment:
        text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return text.strip()


@dataclass(frozen=True)
class RunInstructions:
    """Funkcja zwraca instrukcję systemową przebiegu: główną (z granicą cache) i dopisek dla
    podagentów."""

    main: str
    subagent: str
    #: Skróty i rozmiary części — do dziennika przebiegu (sprawdzenie, co dostał agent).
    description: dict[str, str]


def run_instructions(settings: Settings, options: RunOptions) -> RunInstructions:
    """Instrukcja dla CLI: rdzeń, zasady serwera z instrukcją właściciela, katalog — nad granicą.

    Nad ``__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__`` stoi wszystko, co jest takie samo w każdej
    rozmowie instalacji (cache wspólny dla rozmów konta Claude): rdzeń instrukcji Nexusa,
    trwałe zasady serwera dla Nexusa razem z instrukcją właściciela (``/etc/danaco/zasady/nexus.md``
    = sekcje ``nexus`` z ``serwer.md`` + ``CLAUDE-nexus.md``) i katalog materiałów. Programów
    serwera tu nie ma: dziedziny niesie instrukcja serwera narzędzi (``programy_serwera``).
    Pod granicą — część zależna od konta (konto próbne); fragment trybu dokleja CLI na końcu
    (``--append-system-prompt-file``). Podagenci dostają zasady i katalog materiałów
    (``--append-subagent-system-prompt-file``).
    """
    core, directory, variable = instructions_parts(
        settings.claude_subagents,
        settings.claude_web_tools,
        settings.max_subagents,
        guest=options.guest,
    )
    rules = text_file(settings.claude_server_rules, without_comment=True)
    if not rules:
        logger.warning(
            "Brak zasad serwera dla Nexusa (%s) — instrukcja bez nich", settings.claude_server_rules
        )
    sections = [core.strip()]
    if rules:
        sections.append(rules)
    if directory.strip():
        sections.append(directory.strip())
    stala = "\n\n".join(sections)
    main = f"{stala}\n\n{BOUNDARY_MARKER}\n\n{variable.strip()}\n"
    subagent = "\n\n".join(section for section in sections[1:]) + "\n" if len(sections) > 1 else ""

    def digest(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12] if text else "brak"

    description = {
        "rdzen": f"{len(core)} zn.",
        "zasady": f"{digest(rules)} ({len(rules)} zn.)",
        "katalog": f"{digest(directory)} ({len(directory)} zn.)",
        "stala": digest(stala),
    }
    return RunInstructions(main, subagent, description)


@dataclass(frozen=True)
class RunFiles:
    """Pliki konfiguracji CLI jednego przebiegu w jego katalogu (widocznym w piaskownicy)."""

    directory: Path

    @property
    def instructions(self) -> Path:
        return self.directory / "instrukcja.txt"

    @property
    def mode(self) -> Path:
        return self.directory / "tryb.txt"

    @property
    def subagent(self) -> Path:
        return self.directory / "podagent.txt"

    @property
    def settings(self) -> Path:
        return self.directory / "ustawienia.json"

    @property
    def agents(self) -> Path:
        return self.directory / "agenci.json"


def run_settings(
    settings: Settings, options: RunOptions, hooks: Path | None = None, areas: Path | None = None
) -> dict[str, Any]:
    """Funkcja zapisuje plik ``--settings`` profilu ze ścieżką skryptów hooków (``hooki``; bez niej
    — z wydania).

    ``dziedziny`` — gotowa odpowiedź hooka ``SubagentStart`` z drzewem dziedzin programów
    (``kontekst_podagenta``): podagent nie widzi instrukcji serwera narzędzi, a dziedziny ma znać
    od startu tak jak agent główny, bez wpisywania ich do instrukcji systemowej.
    """
    data = cli_settings(settings, config_profile(options))
    directory = str((hooks or cli_config_directory(settings) / "hooks").resolve())
    text = json.dumps(data, ensure_ascii=False).replace("<katalog-konfiguracji>/hooks", directory)
    result: dict[str, Any] = json.loads(text)
    if areas is not None:
        hook = {"type": "command", "command": f"/usr/bin/cat {areas.resolve()}", "timeout": 10}
        result.setdefault("hooks", {}).setdefault("SubagentStart", []).append({"hooks": [hook]})
    return result


#: Funkcja zwraca plik z odpowiedzią hooka ``SubagentStart`` (dziedziny programów dla podagenta) w
#: katalogu hooków.
SUBAGENT_AREAS = "dziedziny-podagenta.json"


def subagent_context() -> str:
    """Funkcja zwraca odpowiedź hooka ``SubagentStart``: drzewo dziedzin programów i wykaz maszyn
    jako dodatkowy kontekst podagenta.

    Pusty napis, gdy katalogu programów nie ma — hooka wtedy nie ma.
    """
    from nexus_agent.programs import machine_catalog

    areas = machine_catalog.knowledge_for_instructions()
    if not areas:
        return ""
    output = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": areas}}
    return json.dumps(output, ensure_ascii=False)


def copy_hooks(settings: Settings, run_dir: Path) -> Path:
    """Skrypty hooków przebiegu obok jego katalogu (``cli-<id>-hooki``), wpuszczane tylko do
    odczytu.

    Katalog zadania jest w piaskownicy zapisywalny, a katalog wydania nie powinien być w niej
    widoczny — kopia w osobnym katalogu, montowana tylko do odczytu, nie da się podmienić
    poleceniem agenta. Znika razem z katalogiem zadania.
    """
    hooks = run_dir.with_name(f"{run_dir.name}-hooki")
    remove_tree(hooks)
    hooks.mkdir(parents=True, exist_ok=True)
    # Same treści, bez praw: pliki wydania są tylko do odczytu, a kopia ma dać się usunąć po
    # przebiegu (także przy kolejnej próbie na innym koncie Claude w tym samym przebiegu).
    for file in sorted((cli_config_directory(settings) / "hooks").iterdir()):
        if file.is_file():
            shutil.copyfile(file, hooks / file.name)
    return hooks


def prepare_files(
    settings: Settings, options: RunOptions, directory: Path, hooks: Path | None = None
) -> RunFiles:
    """Zapisuje pliki przebiegu: instrukcję, fragment trybu, dopisek podagentów, ustawienia,
    agentów."""
    directory.mkdir(parents=True, exist_ok=True)
    files = RunFiles(directory)
    instructions = run_instructions(settings, options)
    files.instructions.write_text(instructions.main, encoding="utf-8")
    # Plik zostaje tylko wtedy, gdy przebieg go używa: jego obecność włącza flagę w build_command.
    for redundant in (files.mode, files.subagent, files.agents):
        redundant.unlink(missing_ok=True)
    mode = mode_instruction(options.mode)
    if mode:
        files.mode.write_text(mode + "\n", encoding="utf-8")
    if settings.claude_subagents and instructions.subagent:
        files.subagent.write_text(instructions.subagent, encoding="utf-8")
    areas: Path | None = None
    context = subagent_context() if settings.claude_subagents else ""
    if context:
        # W katalogu hooków, montowanym w piaskownicy tylko do odczytu: agent nie podmieni
        # podagentom
        # kontekstu. Bez kopii hooków (wywołanie bez piaskownicy) plik leży w katalogu przebiegu.
        areas = (hooks or directory) / SUBAGENT_AREAS
        areas.write_text(context, encoding="utf-8")
    files.settings.write_text(
        json.dumps(run_settings(settings, options, hooks, areas), ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    if settings.claude_subagents:
        files.agents.write_text(
            json.dumps(agent_definitions(settings, options), ensure_ascii=False, indent=1),
            encoding="utf-8",
        )
    logger.info(
        "Instrukcja przebiegu (%s): %s",
        options.mode,
        ", ".join(f"{key}={value}" for key, value in instructions.description.items()),
    )
    return files


def code_root() -> str:
    """Katalog, z którego importuje się pakiet ``nexus_agent`` w tym procesie.

    Trafia do ``PYTHONPATH`` serwera MCP, żeby narzędzia i agent pochodziły z jednego kodu.
    """
    return str(Path(__file__).resolve().parents[2])


def mcp_config(
    run_id: uuid.UUID,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    guest: bool = False,
    project: Path | None = None,
) -> dict[str, Any]:
    """Funkcja zwraca konfigurację serwera MCP narzędzi dla jednego zadania.

    ``DANACO_NEXUS_2_OWNER_ID`` wskazuje konto, w którego przestrzeni pracują narzędzia: skrzynka
    pocztowa, chmura i baza wiedzy należą do konta, a nie do serwera.
    ``DANACO_NEXUS_2_TRIAL_ACCOUNT=1``
    mówi narzędziom, że konto jest kontem próbnym (gość) — runner ustala to raz na przebieg.
    ``DANACO_NEXUS_2_PROJECT_DIRECTORY`` (sesja modułu Kod) to katalog roboczy sesji — narzędzie
    ``environment`` przesyła go do maszyny strefy i tam zwraca wyniki.
    """
    root = code_root()
    current_path = os.environ.get("PYTHONPATH", "")
    return {
        "mcpServers": {
            MCP_SERVER_NAME: {
                "type": "stdio",
                "command": sys.executable,
                "args": ["-m", "nexus_agent.tools.server"],
                "env": {
                    "PYTHONPATH": f"{root}{os.pathsep}{current_path}".rstrip(os.pathsep),
                    "DANACO_NEXUS_2_RUN_ID": str(run_id),
                    "DANACO_NEXUS_2_CONVERSATION_ID": str(conversation_id),
                    "DANACO_NEXUS_2_OWNER_ID": str(owner_id),
                    **({"DANACO_NEXUS_2_TRIAL_ACCOUNT": "1"} if guest else {}),
                    **({PROJECT_DIRECTORY_VARIABLE: str(project)} if project is not None else {}),
                },
            }
        }
    }


def mcp_environment(
    run_id: uuid.UUID,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    guest: bool = False,
    project: Path | None = None,
) -> dict[str, str]:
    """Funkcja zwraca środowisko serwera MCP uruchamianego przez most (poza piaskownicą).

    To środowisko serwera, a nie procesu CLI: narzędzia potrzebują bazy danych i magazynu
    plików. ``DANACO_NEXUS_2_OWNER_ID`` wskazuje konto, w którego przestrzeni pracują;
    ``DANACO_NEXUS_2_TRIAL_ACCOUNT`` ustawione na „1” oznacza konto próbne (gościa). Wartość
    dziedziczona z
    procesu serwera nie może podnieść uprawnień, więc bez gościa zmienna jest zawsze usuwana.
    """
    environment = {
        **os.environ,
        **bwrap_secrets.secrets_for_mcp_process(),
        "DANACO_NEXUS_2_RUN_ID": str(run_id),
        "DANACO_NEXUS_2_CONVERSATION_ID": str(conversation_id),
        "DANACO_NEXUS_2_OWNER_ID": str(owner_id),
    }
    if guest:
        environment["DANACO_NEXUS_2_TRIAL_ACCOUNT"] = "1"
    else:
        environment.pop("DANACO_NEXUS_2_TRIAL_ACCOUNT", None)
    # Katalog projektu podaje wyłącznie runner (sesja Kod); odziedziczonej wartości nie ma.
    environment.pop(PROJECT_DIRECTORY_VARIABLE, None)
    if project is not None:
        environment[PROJECT_DIRECTORY_VARIABLE] = str(project)
    return environment


def session_tools(settings: Settings, options: RunOptions) -> list[str]:
    """Wbudowane narzędzia CLI dostępne w sesji (``--tools``); podagenci dziedziczą ten zestaw."""
    tools = ["ToolSearch"]
    if settings.claude_subagents:
        tools += ["Agent", "Workflow"]
    if settings.claude_web_tools:
        tools += WEB_TOOLS
    if options.mode == "code" and options.workspace is not None:
        tools += CODE_TOOLS
    return tools


def agent_definitions(settings: Settings, options: RunOptions) -> dict[str, Any]:
    """Funkcja zwraca definicję podagenta ``pomocnik`` (``--agents``): narzędzia sesji bez zlecania
    dalej."""
    from nexus_agent.tools import registry

    tools = [f"{MCP_PREFIX}{name}" for name in registry.agent_names()]
    tools += [
        tool for tool in session_tools(settings, options) if tool not in ("Agent", "Workflow")
    ]
    definition: dict[str, Any] = {
        "description": (
            "Podagent Danaco Nexus do wydzielonej części zadania: praca na plikach narzędziami "
            "Nexusa, analiza, wyszukiwanie w sieci"
            + (", zmiany w kodzie projektu" if options.mode == "code" else "")
            + ". Uruchamiaj równolegle dla niezależnych części."
        ),
        "prompt": SUBAGENT_PROMPT
        + ("\n\n" + mode_instruction(options.mode) if options.mode == "code" else ""),
        "tools": tools,
    }
    if settings.claude_subagent_model:
        definition["model"] = settings.claude_subagent_model
    return {SUBAGENT_TYPE: definition}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
