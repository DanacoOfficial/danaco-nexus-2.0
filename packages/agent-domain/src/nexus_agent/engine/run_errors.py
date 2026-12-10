# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/run_errors.py
# Responsibility:   Implements run_errors.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wyjątki sterujące przebiegiem agenta i opcje jednego przebiegu."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class RunCancelled(Exception):
    """Wyjątek oznacza przebieg anulowany przez użytkownika."""


class RunTimedOut(Exception):
    """Przebieg przekroczył limit czasu."""


class RunInterrupted(Exception):
    """Wyjątek oznacza przebieg przerwany przez zatrzymanie procesu roboczego."""


class RunStopped(Exception):
    """Wyjątek oznacza przebieg zatrzymany przez strażnika: „kredyty” albo „bezczynnosc”."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class CliFailure(Exception):
    """CLI zakończył działanie bez wyniku albo nie mógł wystartować."""


class JobError(CliFailure):
    """Powód niepowodzenia, który dotyczy zlecenia użytkownika, a nie silnika.

    Taki komunikat trafia do użytkownika bez zmian: mówi, co poprawić (na przykład brakujący
    projekt w module Kod). Wszystko, co pochodzi z silnika, przechodzi przez
    ``friendly_error`` i jest zastępowane komunikatem ogólnym.
    """


class MissingSandbox(CliFailure):
    """Przebieg bez działającej piaskownicy: CLI nie startuje (jak terminal modułu Kod).

    Bez piaskownicy proces CLI widziałby cały dysk serwera — kod Nexusa, cudze projekty
    i zapisy sesji wszystkich kont. Odmowa dotyczy każdego konta, gdy piaskownica jest włączona,
    a ``bwrap`` nie działa; jawne ``sandbox_enabled=False`` dopuszcza wyłącznie właściciela
    instalacji. Komunikat trafia do użytkownika bez zmian.
    """

    def __init__(self) -> None:
        super().__init__(
            "Agent jest chwilowo niedostępny (brak piaskownicy na serwerze) — zadanie nie zostało "
            "rozpoczęte. Spróbuj ponownie za jakiś czas; jeśli wróci, napisz do nas."
        )


@dataclass(frozen=True)
class RunOptions:
    """Klasa przechowuje ustawienia przebiegu wynikające z rozmowy i wiadomości."""

    mode: str = "chat"
    workspace: Path | None = None
    voice: bool = False
    #: Katalog ``.git`` projektu, gdy sesja pracuje w osobnym drzewie roboczym (``git worktree``):
    #: drzewo trzyma w nim tylko wskaźnik, a obiekty i gałęzie leżą w repozytorium projektu.
    project_git: Path | None = None
    #: Konto próbne (gość) — ustalone raz na przebieg; steruje podpowiedzią systemową i serwerem
    #: MCP.
    guest: bool = False


@dataclass
class RunOutcome:
    """Klasa przechowuje wynik jednego przebiegu: stan końcowy zapisywany w bazie i okoliczności
    jego rozliczenia."""

    status: str = "done"
    error: str = ""
    end_reason: str = ""
    #: Odmowa przed startem (na przykład bez piaskownicy): praca się nie odbyła, więc nie kosztuje
    #: nic.
    denial: bool = False
    #: Przebieg wraca do kolejki po restarcie procesu roboczego i wznawia sesję CLI.
    resume: bool = False
    #: Same polecenia „/”, na które odpowiada Nexus — CLI nie wystartowało.
    without_cli: bool = False

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
