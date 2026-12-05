# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/command_catalog.py
# Responsibility:   Implements command_catalog.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Katalog poleceń „/”: grupy, stany i wykaz poleceń CLI z opisami dla menu."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal

State = Literal["dozwolone", "zablokowane", "zastapione"]


Group = Literal["praca", "orkiestracja", "skille", "informacje"]


#: Kolejność grup w menu i ich nazwy dla człowieka.
GROUP: dict[str, str] = {
    "praca": "Praca w rozmowie",
    "orkiestracja": "Orkiestracja",
    "skille": "Skille",
    "informacje": "Informacje",
}


CODE_MODE = "code"


#: Kształt polecenia: ukośnik, nazwa (litery, cyfry, myślnik, dwukropek przestrzeni nazw), potem
#: koniec albo biały znak. ``/usr/bin/x`` nie pasuje (po nazwie stoi ukośnik) i idzie jako tekst.
PATTERN = re.compile(r"^/([A-Za-z_][A-Za-z0-9_:-]*)(?:\s+(.*))?$", re.DOTALL)


@dataclass(frozen=True)
class Command:
    """Jedno polecenie „/” i decyzja, co z nim robi Nexus."""

    name: str
    state: State
    group: Group
    #: Opis po polsku dla klienta (etykieta w menu poleceń).
    description: str
    #: Uzasadnienie decyzji (raport, diagnostyka; nie trafia do klienta poza powodem blokady).
    justification: str
    #: Podpowiedź argumentów w menu, na przykład ``<warunek>``.
    arguments: str = ""
    #: Tryby rozmowy, w których polecenie ma sens; puste = każdy.
    modes: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    #: Polecenie lokalne CLI, które oddaje komunikat zamiast pracy modelu: Nexus podmienia go na ten
    #: tekst.
    confirmation: str = ""
    #: Dla ``zablokowane``: zdanie dla klienta, dlaczego polecenia nie ma.
    reason: str = ""


def _d(name: str, group: Group, description: str, justification: str, **rest: Any) -> Command:
    return Command(name, "dozwolone", group, description, justification, **rest)


def _z(name: str, group: Group, description: str, justification: str, **rest: Any) -> Command:
    return Command(name, "zastapione", group, description, justification, **rest)


def _b(name: str, reason: str, justification: str, group: Group = "informacje") -> Command:
    return Command(name, "zablokowane", group, "", justification, reason=reason)


CONFIG = "Ustawienia silnika agenta ustala Nexus — tego polecenia nie ma w rozmowie."


NOT_IN_SERVICE = "To polecenie nie działa w Nexusie."


COMMANDS: tuple[Command, ...] = (
    # --- praca w rozmowie -----------------------------------------------------------------
    _d(
        "compact",
        "praca",
        "Streszcza dotychczasową rozmowę, żeby zwolnić miejsce w kontekście agenta.",
        "Polecenie lokalne CLI działające na kontekst tej sesji; bez wpływu na konfigurację.",
        arguments="[na czym się skupić]",
        confirmation="Streściłem dotychczasową rozmowę — kontekst jest lżejszy, wątek zostaje.",
    ),
    _d(
        "recap",
        "praca",
        "Krótkie podsumowanie tego, co zrobiliśmy dotąd w tej rozmowie.",
        "Polecenie lokalne CLI: streszczenie bieżącej sesji; tylko odczyt.",
    ),
    _z(
        "btw",
        "praca",
        "Wtrącenie w trakcie pracy agenta — uwaga albo pytanie bez przerywania zadania.",
        "W trybie -p CLI odpowiada „isn't available”; Nexus ma dopiski z czasu pracy, więc treść "
        "po /btw idzie do agenta jako zwykły dopisek.",
        arguments="<treść>",
    ),
    _z(
        "plan",
        "praca",
        "Agent najpierw przygotowuje plan wykonania i czeka na Twoją akceptację.",
        "Tryb planowania CLI wymaga hosta uprawnień i w -p nie działa; Nexus przepisuje polecenie "
        "na prośbę o plan bez wykonywania zmian.",
        arguments="<zadanie>",
    ),
    _z(
        "rename",
        "praca",
        "Zmienia tytuł tej rozmowy.",
        "W CLI zmienia nazwę sesji silnika, niewidoczną w Nexusie; Nexus zmienia tytuł rozmowy.",
        arguments="<nowy tytuł>",
    ),
    _z(
        "clear",
        "praca",
        "Czysta karta: podpowiada, jak zacząć nową rozmowę (ta zostaje bez zmian).",
        "W CLI czyści kontekst sesji, której historia w Nexusie by została — rozjazd historii "
        "i kontekstu; odpowiednikiem jest nowa rozmowa.",
    ),
    # --- orkiestracja ---------------------------------------------------------------------
    _d(
        "goal",
        "orkiestracja",
        "Cel z warunkiem końca: agent pracuje, dopóki warunek nie zostanie spełniony.",
        "Działa w -p (hook Stop oceniany modelem); dotyczy wyłącznie tej sesji.",
        arguments="<warunek ukończenia>",
    ),
    _z(
        "agents",
        "orkiestracja",
        "Podagenci dostępni w rozmowie, Twoi zapisani agenci i podagenci pracujący teraz.",
        "W CLI kreator usunięty; lista wbudowanych typów Anthropic nie dotyczy Nexusa.",
        aliases=("list-agents",),
    ),
    _z(
        "tasks",
        "orkiestracja",
        "Zadania w toku na Twoim koncie i prace w tle w tej rozmowie.",
        "W -p „isn't available”; Nexus zna zadania i podagentów z własnej bazy.",
    ),
    _z(
        "deep-research",
        "orkiestracja",
        "Pogłębione badanie tematu z wieloma źródłami i sprawdzeniem ustaleń.",
        "Skill CLI uruchamia workflow (wyłączony w Nexusie); Nexus przepisuje polecenie na \
zlecenie "
        "badania wykonywane narzędziami sieci i podagentami.",
        arguments="<temat>",
    ),
    # --- skille ---------------------------------------------------------------------------
    _d(
        "simplify",
        "skille",
        "Przegląd zmienionego kodu: uproszczenia, powtórzenia, wydajność — i poprawki.",
        "Skill wbudowany; pracuje na projekcie sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "code-review",
        "skille",
        "Przegląd zmian w kodzie pod kątem błędów, z listą ustaleń.",
        "Skill wbudowany (alias /review); tylko odczyt projektu.",
        modes=(CODE_MODE,),
        aliases=("review",),
        arguments="[zakres]",
    ),
    _d(
        "security-review",
        "skille",
        "Przegląd bezpieczeństwa zmian w projekcie.",
        "Skill wbudowany; tylko odczyt projektu.",
        modes=(CODE_MODE,),
    ),
    _d(
        "verify",
        "skille",
        "Sprawdza zmianę w działającej aplikacji: uruchomienie i obserwacja wyniku.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "run",
        "skille",
        "Uruchamia aplikację projektu i sprawdza, czy działa.",
        "Skill wbudowany; działa w piaskownicy sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "init",
        "skille",
        "Analizuje projekt i zapisuje w repozytorium jego opis dla asystentów kodu.",
        "Skill wbudowany; zapisuje jeden plik w projekcie sesji Kod.",
        modes=(CODE_MODE,),
    ),
    _d(
        "dataviz",
        "skille",
        "Zasady dobrego wykresu i wizualizacji danych przy tworzeniu grafiki.",
        "Skill wbudowany z wiedzą; bez skutków ubocznych.",
    ),
    _d(
        "claude-api",
        "skille",
        "Wiedza o budowie aplikacji korzystających z API modeli językowych Anthropic.",
        "Skill wbudowany z dokumentacją SDK; przydatny przy kodzie klienta.",
        modes=(CODE_MODE,),
    ),
    # --- informacje -----------------------------------------------------------------------
    _z(
        "help",
        "informacje",
        "Lista poleceń dostępnych w rozmowie.",
        "W -p „isn't available”; Nexus pokazuje własną listę.",
        aliases=("skills",),
    ),
    _z(
        "context",
        "informacje",
        "Ile kontekstu zajmuje ta rozmowa.",
        "CLI liczy kontekst dodatkowymi wywołaniami i podaje nazwę modelu; Nexus liczy z danych "
        "zużycia ostatniego zadania.",
    ),
    _z(
        "usage",
        "informacje",
        "Zużycie tej rozmowy: zadania, tokeny i kredyty.",
        "CLI pokazuje koszt w dolarach i dane silnika; Nexus — zużycie i kredyty rozmowy.",
        aliases=("cost", "stats"),
    ),
    _z(
        "status",
        "informacje",
        "Stan rozmowy: tryb, projekt, zadanie w toku.",
        "W -p „isn't available”; Nexus zna stan rozmowy z bazy.",
    ),
    _z(
        "insights",
        "informacje",
        "Podsumowanie Twojej pracy z agentem z ostatnich 30 dni.",
        "CLI czyta historię profilu silnika (wspólnego dla usługi) i wysyła ją do modelu; Nexus "
        "liczy z danych konta.",
    ),
    # --- zablokowane: konfiguracja i konto CLI --------------------------------------------
    _b(
        "config",
        CONFIG,
        "Zapisuje ustawienia w settings.json profilu CLI (próba: /config model=haiku).",
    ),
    _b("model", CONFIG, "Zmienia model sesji poza kontrolą Nexusa (koszt, limity kont)."),
    _b("effort", CONFIG, "Zmienia effort sesji (koszt); effort ustala Nexus według trybu."),
    _b("fast", CONFIG, "Tryb szybki zmienia koszt i cache; w Agent SDK niedostępny."),
    _b("autocompact", CONFIG, "Zapisuje autoCompactWindow w settings.json profilu CLI."),
    _b("output-style", CONFIG, "Styl odpowiedzi to konfiguracja CLI."),
    _b("color", CONFIG, "Kolor sesji terminala — bez znaczenia w Nexusie."),
    _b("mcp", CONFIG, "Włącza i wyłącza serwery MCP (np. narzędzia Nexusa)."),
    _b("reload-plugins", CONFIG, "Przeładowuje wtyczki z profilu CLI."),
    _b("reload-skills", CONFIG, "Przeładowuje skille z profilu CLI."),
    _b("permissions", CONFIG, "Reguły uprawnień CLI; w -p niedostępne."),
    _b("hooks", CONFIG, "Hooki CLI; w -p niedostępne."),
    _b("plugin", CONFIG, "Instalacja wtyczek CLI; w -p niedostępne."),
    _b("sandbox", CONFIG, "Piaskownica CLI; w -p niedostępne."),
    _b("add-dir", CONFIG, "Dodaje katalog roboczy CLI; w -p niedostępne."),
    _b("memory", CONFIG, "Edycja plików pamięci CLI (CLAUDE.md) w profilu; w -p niedostępne."),
    _b("update-config", CONFIG, "Skill edytujący settings.json."),
    _b("fewer-permission-prompts", CONFIG, "Skill dopisujący reguły allow do ustawień projektu."),
    _b("auto-mode-setup", CONFIG, "Konfiguracja trybu auto (klasyfikator), wyłączonego w Nexusie."),
    _b("login", CONFIG, "Logowanie konta silnika."),
    _b("logout", CONFIG, "Wylogowanie konta silnika."),
    _b("upgrade", CONFIG, "Plan konta silnika."),
    _b("extra-usage", CONFIG, "Limity konta silnika."),
    _b("privacy-settings", CONFIG, "Ustawienia prywatności konta silnika."),
    _b("theme", CONFIG, "Wygląd terminala."),
    _b("keybindings", CONFIG, "Skróty klawiszowe terminala."),
    _b("terminal-setup", CONFIG, "Konfiguracja terminala."),
    _b("statusline", CONFIG, "Pasek stanu terminala."),
    _b("vim", CONFIG, "Tryb edycji terminala."),
    _b("ide", CONFIG, "Integracja z edytorem na komputerze."),
    _b("install-github-app", CONFIG, "Instalacja aplikacji GitHub na koncie silnika."),
    _b("remote-control", CONFIG, "Zdalne sterowanie sesją silnika z claude.ai."),
    # --- zablokowane: wnętrze CLI i bezpieczeństwo ----------------------------------------
    _b(
        "heapdump",
        NOT_IN_SERVICE,
        "Zrzut pamięci procesu CLI do pliku — w pamięci jest token konta.",
    ),
    _b(
        "debug",
        NOT_IN_SERVICE,
        "Skill włącza dziennik debugowania CLI i odsyła do plików profilu silnika.",
    ),
    _b(
        "doctor",
        NOT_IN_SERVICE,
        "Skill diagnozy instalacji CLI (44 tys. znaków o konfiguracji silnika).",
    ),
    _b(
        "team-onboarding",
        NOT_IN_SERVICE,
        "Skill o wdrażaniu zespołu w CLI; czyta historię profilu silnika.",
    ),
    _b(
        "run-skill-generator",
        NOT_IN_SERVICE,
        'Tworzy skille CLI, których Nexus nie wczytuje (--setting-sources "").',
    ),
    _b("plugin-authoring", NOT_IN_SERVICE, "Tworzenie wtyczek CLI (od 2.1.287)."),
    _b("workflow-authoring", NOT_IN_SERVICE, "Workflowy CLI są w Nexusie wyłączone."),
    _b("__remote-workflow", NOT_IN_SERVICE, "Polecenie wewnętrzne sesji zdalnej CCR."),
    _b("workflow-launch-exec", NOT_IN_SERVICE, "Polecenie wewnętrzne workflowów."),
    _b("workflows", NOT_IN_SERVICE, "Workflowy CLI są wyłączone; w -p „isn't available”."),
    _b(
        "batch",
        (
            "Równoległe zmiany w osobnych drzewach roboczych nie są dostępne — zleć zadanie zwykłą "
            "wiadomością."
        ),
        (
            "Skill wymaga izolacji podagentów w worktree (deny Agent(isolation:*)) i repozytorium "
            "git w cwd."
        ),
    ),
    _b(
        "loop",
        "Zadania cykliczne nie są jeszcze dostępne w Nexusie.",
        "Skill planuje zadania narzędziem CronCreate (wyłączonym); harmonogram żyje tylko w \
procesie CLI, "
        "który Nexus kończy po wyniku. Wymaga harmonogramu po stronie Nexusa (propozycja: moduł \
Agenci).",
    ),
    _b(
        "schedule",
        "Zadania cykliczne nie są jeszcze dostępne w Nexusie.",
        (
            "Skill zakłada zadania w chmurze na koncie silnika (RemoteTrigger) — działałby na "
            "cudzym koncie."
        ),
    ),
    _b("focus", NOT_IN_SERVICE, "W -p: „/focus isn't available here yet”."),
    _b(
        "rewind",
        "Cofanie rozmowy do wcześniejszego miejsca nie jest jeszcze dostępne w Nexusie.",
        "W -p „isn't available”; wymaga obcięcia historii Nexusa i sesji CLI (propozycja).",
    ),
    _b(
        "fork",
        "Rozgałęzienie rozmowy nie jest jeszcze dostępne w Nexusie.",
        "W -p „isn't available”; odpowiednik: nowa rozmowa z --resume --fork-session (propozycja).",
    ),
    _b("ultrareview", NOT_IN_SERVICE, "Przegląd w chmurze silnika; w -p niedostępny."),
    _b("resume", NOT_IN_SERVICE, "Wznawianie sesji prowadzi Nexus."),
    _b("export", NOT_IN_SERVICE, "Eksport transkryptu CLI; w -p niedostępny."),
    _b("exit", NOT_IN_SERVICE, "Koniec sesji terminala."),
    _b("bug", NOT_IN_SERVICE, "Zgłoszenie błędu do dostawcy silnika."),
    _b("release-notes", NOT_IN_SERVICE, "Zmiany wersji silnika."),
    _b("bashes", NOT_IN_SERVICE, "Polecenia w tle terminala; w -p niedostępne."),
    _b("copy", NOT_IN_SERVICE, "Schowek terminala."),
    _b("branch", NOT_IN_SERVICE, "W -p niedostępne."),
    _b("advisor", NOT_IN_SERVICE, "Narzędzie doradcy wyłączone w Nexusie."),
)


INDEX: dict[str, Command] = {}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
