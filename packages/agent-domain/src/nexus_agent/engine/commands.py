# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/commands.py
# Responsibility:   Implements commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenia „/” w rozmowie z agentem: jedna lista dla runnera, API i interfejsu.

Treść wiadomości zaczynająca się od ``/nazwa`` trafia do Claude Code CLI jako polecenie: CLI
wykonuje je u siebie (na przykład ``/config`` zapisuje ustawienia profilu) albo wstrzykuje
instrukcję
skilla. Klient nie może więc wysyłać do CLI dowolnych poleceń. Każde polecenie, które CLI zna
(inwentaryzacja próbą na CLI 2.1.283–2.1.287 w trybie ``-p`` ze ``stream-json``), ma tu jeden
z trzech stanów:

* ``dozwolone`` — działa na pracę agenta albo rozmowę i jest bezpieczne dla klienta; idzie do CLI
  bez zmian (ewentualnie tylko w trybie Kod);
* ``zablokowane`` — zmienia konfigurację albo konto CLI, odsłania jego wnętrze albo w trybie
  usługi nie działa; nic nie trafia do CLI, klient dostaje komunikat z powodem;
* ``zastapione`` — Nexus robi to sam: odpowiada z własnych danych (zużycie, stan, podagenci)
  albo przepisuje polecenie na zwykłą wiadomość (``/btw``, ``/plan``, ``/deep-research``).

Polecenie spoza listy nie trafia do CLI (komunikat z podpowiedzią). Tekst, który tylko zaczyna
się ukośnikiem, ale nie ma kształtu polecenia (na przykład ścieżka ``/usr/bin/python``), idzie dalej
jako
zwykła wiadomość. Menu poleceń w polu wpisywania pokazuje polecenia ``dozwolone``
i ``zastapione`` z tej samej listy (``GET /api/agent/v1/commands``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from nexus_agent.engine.command_catalog import COMMANDS, GROUP, INDEX, PATTERN, Command

for _pol in COMMANDS:
    for _key in (_pol.name, *_pol.aliases):
        if _key in INDEX:
            raise RuntimeError(f"polecenie /{_key} zdefiniowane dwa razy")
        INDEX[_key] = _pol


def command(name: str) -> Command | None:
    """Polecenie po nazwie albo aliasie (bez ukośnika, wielkość liter bez znaczenia)."""
    return INDEX.get(name.lower())


def for_menu(mode: str | None = None) -> list[dict[str, Any]]:
    """Polecenia, które klient może wpisać (dozwolone i zastąpione), w kolejności grup."""
    order = list(GROUP)
    result = [
        {
            "nazwa": pol.name,
            "grupa": pol.group,
            "grupa_nazwa": GROUP[pol.group],
            "opis": pol.description,
            "argumenty": pol.arguments,
            "tryby": list(pol.modes),
            "aliasy": list(pol.aliases),
        }
        for pol in COMMANDS
        if pol.state != "zablokowane" and (mode is None or not pol.modes or mode in pol.modes)
    ]
    return sorted(result, key=lambda w: (order.index(w["grupa"]), w["nazwa"]))


@dataclass
class Decision:
    """Klasa opisuje, co zrobić z jedną wiadomością klienta."""

    #: Tekst dla CLI (bez zmian albo przepisany); ``None`` — nic nie trafia do CLI.
    to_cli: str | None
    #: Pole zawiera rozpoznane polecenie (``None`` dla zwykłej wiadomości).
    command: Command | None = None
    #: Pole zawiera nazwę wpisaną przez klienta (także nieznaną).
    name: str = ""
    arguments: str = ""
    #: Pole zawiera gotową odpowiedź dla klienta (blokada, nieznane polecenie, zły tryb).
    response: str = ""
    #: Odpowiedź liczy Nexus z danych rozmowy (``odpowiedz_lokalna``).
    local: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


def recognize(text: str, mode: str = "chat") -> Decision:
    """Decyzja dla treści wiadomości: zwykły tekst, polecenie do CLI albo odpowiedź Nexusa."""
    trial = text.lstrip()
    match = PATTERN.match(trial)
    if not match:
        # Zwykły tekst (także ścieżka zaczynająca się od ukośnika) — bez zmian.
        return Decision(to_cli=text)
    name = match.group(1)
    arguments = (match.group(2) or "").strip()
    pol = command(name)
    if pol is None:
        return Decision(
            to_cli=None,
            name=name,
            arguments=arguments,
            response=(
                f"Nie znam polecenia /{name}. Listę poleceń zobaczysz po wpisaniu „/” w polu "
                "wiadomości albo poleceniem /help."
            ),
        )
    if pol.state == "zablokowane":
        return Decision(
            to_cli=None, command=pol, name=name, arguments=arguments, response=pol.reason
        )
    if pol.modes and mode not in pol.modes:
        return Decision(
            to_cli=None,
            command=pol,
            name=name,
            arguments=arguments,
            response=(
                f"Polecenie /{pol.name} działa w sesji modułu Kod — otwórz projekt i wpisz je tam."
            ),
        )
    if pol.state == "dozwolone":
        # Alias idzie pod nazwą kanoniczną: CLI zna ją we wszystkich wersjach.
        return Decision(
            to_cli=f"/{pol.name}" + (f" {arguments}" if arguments else ""),
            command=pol,
            name=name,
            arguments=arguments,
        )
    rewritten = rewrite(pol, arguments)
    if rewritten is not None:
        return Decision(to_cli=rewritten, command=pol, name=name, arguments=arguments)
    if pol.name in ("btw", "plan", "deep-research"):
        return Decision(
            to_cli=None,
            command=pol,
            name=name,
            arguments=arguments,
            response=f"Po /{pol.name} wpisz treść, np. /{pol.name} {pol.arguments}.",
        )
    return Decision(to_cli=None, command=pol, name=name, arguments=arguments, local=True)


def rewrite(pol: Command, arguments: str) -> str | None:
    """Polecenie zastąpione zwykłą wiadomością dla agenta (``None``, gdy odpowiada Nexus)."""
    if not arguments:
        return None
    if pol.name == "btw":
        return arguments
    if pol.name == "plan":
        return (
            "Przygotuj plan wykonania poniższego zadania: kroki, pliki albo materiały, ryzyka i \
sposób "
            "sprawdzenia wyniku. Nie wykonuj jeszcze żadnych zmian ani działań — przedstaw plan "
            "i poczekaj na moją akceptację.\n\n" + arguments
        )
    if pol.name == "deep-research":
        return (
            "Przeprowadź pogłębione badanie tematu poniżej: wiele niezależnych źródeł, sprawdzenie "
            "kluczowych ustaleń w drugim źródle, sprzeczności opisane wprost. Niezależne wątki \
zlecaj "
            "równolegle podagentom. Na końcu raport z wnioskami i listą źródeł (adresy).\n\nTemat: "
            + arguments
        )
    return None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
