"""Przebieg agenta przez Claude Code CLI.

Każde zadanie uruchamia ``claude -p`` w trybie ``stream-json``. Narzędzia
Nexusa dostarcza serwer MCP (``nexus.mcp_server``) uruchamiany przez CLI
na czas zadania. Kontekst rozmowy utrzymuje sesja CLI: pierwsze zadanie
rozmowy tworzy ją (``--session-id``), kolejne wznawiają (``--resume``).

Tryb rozmowy (``Conversation.meta["mode"]``: ``chat``, ``research``, ``code``,
``strona``) dokleja instrukcję z ``nexus/agent/tryby/<tryb>.md``; tryb ``code``
dodaje narzędzia programistyczne CLI ograniczone do katalogu projektu.
Podagenci (narzędzie Agent) dziedziczą ograniczony zestaw narzędzi sesji;
ich zdarzenia (``parent_tool_use_id``) trafiają do interfejsu jako elementy
zagnieżdżone.

Strumień zdarzeń CLI jest tłumaczony na zdarzenia interfejsu (``RunEvent``),
wpisy historii (``Message``) i rejestr wywołań narzędzi (``ToolCall``).
Anulowanie przerywa turę żądaniem ``interrupt`` (tura zostaje w zapisie sesji), a potem kończy
całą grupę procesów CLI (razem z serwerem MCP i podagentami).
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import os
import re
import shutil
import signal
import sys
import tempfile
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select, update

import nexus as nexus_pakiet
from nexus import dopiski, incognito
from nexus.agent import konta, most_mcp, piaskownica, polecenia, posrednik_sieci, sesje_kodu
from nexus.agent.prompt import SUBAGENT_PROMPT, czesci_instrukcji
from nexus.agent.przestrzenie import ZMIENNA_KATALOG_PROJEKTU, WorkspaceError, projekt_konta
from nexus.config import Settings
from nexus.db import (
    ADMIN_OWNER,
    Conversation,
    Database,
    Message,
    Run,
    RunEvent,
    Setting,
    ToolCall,
    utcnow,
)
from nexus.events import EventBus
from nexus.platnosci import kredyty, pulapy
from nexus.platnosci.grupy import konto_rozliczeniowe

logger = logging.getLogger(__name__)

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
ZNACZNIK_GRANICY = "__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__"
WEB_TOOLS = ["WebSearch", "WebFetch"]
#: Ustawienia CLI wyłącznie z wiersza poleceń, nie z plików. Domyślnie CLI czyta ``settings.json``
#: i ``CLAUDE.md`` z profilu (wspólnego dla kont i zapisywalnego z piaskownicy trybu Kod) oraz
#: z ``.claude`` projektu klienta: ``env.ANTHROPIC_BASE_URL`` wysyła wtedy token subskrypcji
#: pod dowolny adres, ``hooks`` wykonują polecenia (także w wywołaniach CLI poza piaskownicą),
#: a ``CLAUDE.md`` dopisuje treść do cudzych rozmów.
BEZ_USTAWIEN_Z_PLIKOW = ("--setting-sources", "")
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
MODES = ("chat", "research", "code", "strona")
MODES_DIR = Path(__file__).with_name("tryby")
LIMIT_PATTERNS = konta.LIMIT_PATTERNS
AUTH_PATTERNS = konta.AUTH_PATTERNS
TEXT_FLUSH_SECONDS = 0.15
CANCEL_POLL_SECONDS = 1.0
#: Jak często proces roboczy zagląda po dopiski do trwającego zadania.
DOPISKI_CO_S = 1.0
#: Po wyniku tury, bez pracy w tle i bez oczekujących dopisków CLI nie zacznie już sam
#: kolejnej tury; po tylu sekundach ciszy wejście zostaje zamknięte awaryjnie.
CISZA_PO_WYNIKU_S = 60.0
#: Treść dla przebiegu, który wrócił do kolejki po restarcie procesu roboczego: CLI wznawia
#: tę samą sesję i ma dokończyć pracę, a nie zaczynać zadania od nowa.
#: Treść dla przebiegu przeniesionego na inne konto Claude po limicie albo błędzie logowania.
#: Sesja jest ta sama, więc model ma kontekst; polecenie powtarzamy na wypadek, gdyby
#: poprzednia próba padła, zanim trafiło do zapisu sesji.
PROMPT_ZMIANY_KONTA = (
    "Poprzednia próba wykonania tego zadania została przerwana po stronie serwera, zanim "
    "skończyłeś. Jeśli już zacząłeś pracę, kontynuuj od miejsca, w którym przerwałeś, i nie "
    "powtarzaj zrobionych kroków. Polecenie, nad którym pracujesz:\n\n"
)
PROMPT_WZNOWIENIA = (
    "Twoja praca nad tym zadaniem została przerwana restartem serwera. Kontynuuj od miejsca, "
    "w którym przerwałeś; nie zaczynaj od nowa. Polecenia i procesy uruchomione w tle zostały "
    "zatrzymane — jeśli są jeszcze potrzebne, uruchom je ponownie."
)
TERMINATE_GRACE_SECONDS = 5.0
#: Ile CLI ma na zakończenie tury po żądaniu ``interrupt`` i na wyjście po zamknięciu wejścia.
PRZERWANIE_S = 10.0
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
    "Zadania na plikach wykonuj jak zwykle; o wynikach powiedz krótko, pliki pojawią się na ekranie.]"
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


class RunCancelled(Exception):
    """Przebieg anulowany przez użytkownika."""


class RunTimedOut(Exception):
    """Przebieg przekroczył limit czasu."""


class RunInterrupted(Exception):
    """Przebieg przerwany przez zatrzymanie procesu roboczego."""


class RunZatrzymany(Exception):
    """Przebieg zatrzymany przez strażnika: „kredyty” albo „bezczynnosc”."""

    def __init__(self, powod: str) -> None:
        super().__init__(powod)
        self.powod = powod


class CliFailure(Exception):
    """CLI zakończył działanie bez wyniku albo nie mógł wystartować."""


class BladZlecenia(CliFailure):
    """Powód niepowodzenia, który dotyczy zlecenia użytkownika, a nie silnika.

    Taki komunikat trafia do użytkownika bez zmian: mówi, co poprawić (np. brakujący
    projekt w module Kod). Wszystko, co pochodzi z silnika, przechodzi przez
    ``friendly_error`` i jest zastępowane komunikatem ogólnym.
    """


class BrakPiaskownicy(CliFailure):
    """Konto klienta bez działającej piaskownicy: CLI nie startuje (jak terminal modułu Kod).

    Bez piaskownicy proces CLI widziałby cały dysk serwera — kod Nexusa, cudze projekty
    i zapisy sesji wszystkich kont. Właściciel instalacji ma do niego dostęp tak czy inaczej;
    konto klienta nie dostanie go przez agenta. Komunikat trafia do użytkownika bez zmian.
    """

    def __init__(self) -> None:
        super().__init__(
            "Agent jest chwilowo niedostępny (brak piaskownicy na serwerze) — zadanie nie zostało "
            "rozpoczęte. Spróbuj ponownie za jakiś czas; jeśli wróci, napisz do nas."
        )


@dataclass(frozen=True)
class RunOptions:
    """Ustawienia przebiegu wynikające z rozmowy i wiadomości."""

    mode: str = "chat"
    workspace: Path | None = None
    voice: bool = False
    #: Katalog ``.git`` projektu, gdy sesja pracuje w osobnym drzewie roboczym (``git worktree``):
    #: drzewo trzyma w nim tylko wskaźnik, a obiekty i gałęzie leżą w repozytorium projektu.
    git_projektu: Path | None = None
    #: Konto próbne (gość) — ustalone raz na przebieg; steruje podpowiedzią systemową i serwerem MCP.
    gosc: bool = False


def tool_display_name(name: str) -> str:
    """Nazwa narzędzia w interfejsie: bez prefiksu MCP, podagent jako ``podagent``."""
    if name in AGENT_TOOLS:
        return AGENT_CALL_NAME
    return name.removeprefix(MCP_PREFIX)


def conversation_mode(meta: dict[str, Any] | None) -> str:
    """Tryb rozmowy z ``Conversation.meta`` (nieznany = ``chat``)."""
    mode = (meta or {}).get("mode")
    return mode if isinstance(mode, str) and mode in MODES else "chat"


def mode_instruction(mode: str) -> str:
    """Instrukcja trybu z ``tryby/<tryb>.md`` (pusta, gdy pliku nie ma)."""
    if mode not in MODES:
        return ""
    try:
        return (MODES_DIR / f"{mode}.md").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def run_timeout_minutes(settings: Settings, mode: str, gosc: bool = False) -> int:
    """Limit czasu zadania: tryb badań ma dłuższy, konto próbne (``gosc``) — krótszy, gdy ustawiony."""
    if mode == "research":
        ogolny = max(settings.run_timeout_minutes, settings.run_timeout_research_minutes)
        dla_goscia = settings.gosc_run_timeout_research_minutes
    else:
        ogolny = settings.run_timeout_minutes
        dla_goscia = settings.gosc_run_timeout_minutes
    return min(ogolny, dla_goscia) if gosc and dla_goscia > 0 else ogolny


#: Katalog konfiguracji CLI kont Nexusa w profilu: ``<profil>/konta/k<id konta>`` (``CLAUDE_CONFIG_DIR``).
KATALOG_KONT_PROFILU = "konta"


def klucz_konta(wlasciciel: uuid.UUID) -> str:
    """Nazwa katalogu konta w profilu CLI i katalogu projektu sesji (``CLAUDE_CODE_PROJECT_DIR_NAME``).

    ``k`` i 32 znaki szesnastkowe: mieści się w ograniczeniu CLI (1–64 znaki ``[A-Za-z0-9_-]``).
    """
    return f"k{wlasciciel.hex}"


def katalog_konfiguracji_konta(profile: Path, wlasciciel: uuid.UUID) -> Path:
    """``CLAUDE_CONFIG_DIR`` konta: ustawienia, stan i zapisy sesji CLI tylko tego konta."""
    return profile / KATALOG_KONT_PROFILU / klucz_konta(wlasciciel)


def katalog_sesji_konta(profile: Path, wlasciciel: uuid.UUID) -> Path:
    """Katalog zapisów sesji CLI konta (``<CLAUDE_CONFIG_DIR>/projects/<CLAUDE_CODE_PROJECT_DIR_NAME>``).

    CLI zapisuje sesje w katalogu nazwanym zmienną ``CLAUDE_CODE_PROJECT_DIR_NAME`` zamiast nazwy
    wyliczanej z katalogu roboczego, więc wszystkie sesje konta — rozmowy i projekty Kod — leżą
    w jednym miejscu, a cudzych w nim nie ma.
    """
    return katalog_konfiguracji_konta(profile, wlasciciel) / "projects" / klucz_konta(wlasciciel)


def find_session_file(profile: Path, session_id: str) -> Path | None:
    """Plik zapisanej sesji CLI lub ``None``.

    Szuka w katalogach kont (``<profil>/konta/*/projects/*/<id>.jsonl``) i w układzie sprzed
    rozdzielenia kont (``<profil>/projects/*/<id>.jsonl``), z którego ``przenies_sesje`` przenosi
    rozmowę przy jej następnej turze.
    """
    for wzor in (f"{KATALOG_KONT_PROFILU}/*/projects/*/{session_id}.jsonl", f"projects/*/{session_id}.jsonl"):
        znaleziony = next(profile.glob(wzor), None)
        if znaleziony is not None:
            return znaleziony
    return None


def przenies_sesje(profile: Path, session_id: str, wlasciciel: uuid.UUID) -> Path | None:
    """Zapis sesji w katalogu konta: przenosi go tam z innego miejsca profilu (stary układ).

    Razem z plikiem ``<id>.jsonl`` idzie katalog ``<id>/`` (zapisy podagentów, duże wyniki narzędzi).
    Zwraca ścieżkę zapisu w katalogu konta albo ``None``, gdy zapisu nie ma.
    """
    plik = find_session_file(profile, session_id)
    if plik is None:
        return None
    docelowy = katalog_sesji_konta(profile, wlasciciel)
    if plik.parent == docelowy:
        return plik
    docelowy.mkdir(parents=True, exist_ok=True)
    katalog = plik.with_suffix("")
    if katalog.is_dir():
        shutil.move(str(katalog), str(docelowy / katalog.name))
    nowy = docelowy / plik.name
    shutil.move(str(plik), str(nowy))
    logger.info("Zapis sesji CLI %s przeniesiony do katalogu konta %s", session_id, klucz_konta(wlasciciel))
    return nowy


def usun_zapis_sesji(profile: Path, session_id: str) -> bool:
    """Kasuje zapis sesji CLI wraz z katalogiem zapisów podagentów obok; ``True``, gdy był."""
    plik = find_session_file(profile, session_id)
    if plik is None:
        return False
    shutil.rmtree(plik.with_suffix(""), ignore_errors=True)
    plik.unlink(missing_ok=True)
    return True


def read_oauth_token(profile: Path) -> str:
    """Token OAuth konta Claude wybranego teraz do pracy (``nexus.agent.konta``; pusty, gdy brak)."""
    konto = konta.wybierz(profile)
    return konto.token if konto else ""


def cli_environment(
    settings: Settings,
    run_dir: Path,
    code: bool = False,
    konto: konta.Konto | None = None,
    wlasciciel: uuid.UUID = ADMIN_OWNER,
) -> dict[str, str]:
    """Środowisko procesu CLI: katalog konta, token OAuth konta Claude, zmienne usługi, limity MCP.

    Bez ``konto`` token daje konto Claude wybrane teraz (pierwsze bez przerwy po limicie).
    ``wlasciciel`` to konto Nexusa: dostaje własny ``CLAUDE_CONFIG_DIR`` i katalog sesji
    (``CLAUDE_CODE_PROJECT_DIR_NAME``), więc stan CLI i zapisy rozmów kont się nie mieszają.
    Zmienne usługi (wyłączenia funkcji CLI, limity podagentów, TTL cache) pochodzą z pliku
    ``deploy/claude/nexus-<profil>.zmienne.txt`` (``zmienne_cli``).
    """
    profile = settings.claude_profile_dir
    env = dict(os.environ)
    # Agent korzysta z subskrypcji Claude (token OAuth), nigdy z klucza API.
    for name in (
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_AUTH_TOKEN",
        "CLAUDE_CODE_USE_BEDROCK",
        "CLAUDE_CODE_USE_VERTEX",
    ):
        env.pop(name, None)
    env.update(zmienne_cli(settings, "kod" if code else "czat"))
    env["CLAUDE_CONFIG_DIR"] = str(katalog_konfiguracji_konta(profile, wlasciciel))
    env["CLAUDE_CODE_PROJECT_DIR_NAME"] = klucz_konta(wlasciciel)
    env["HOME"] = str(profile.parent)
    if konto is None:
        konto = konta.wybierz(profile)
    if konto is not None:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = konto.token
    env["DISABLE_AUTOUPDATER"] = "1"
    # Wbudowani agenci CLI (general-purpose, Explore, Plan…) z instrukcjami dostawcy znikają;
    # zostają wyłącznie podagenci Nexusa z --agents.
    env["CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS"] = "1"
    # Twardy limit równoległych podagentów i zakaz zlecania dalej (podagent nie powołuje podagentów).
    env["CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"] = str(max(1, settings.agenci_max_podagentow))
    env["CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH"] = "1"
    env["MCP_TIMEOUT"] = str(settings.mcp_startup_timeout_s * 1000)
    env["CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH"] = str(LIMIT_OPISOW_MCP)
    env["MCP_TOOL_TIMEOUT"] = str(settings.tool_timeout_minutes * 60 * 1000)
    env["MAX_MCP_OUTPUT_TOKENS"] = str(settings.max_tool_output_tokens)
    if settings.max_output_tokens:
        env["CLAUDE_CODE_MAX_OUTPUT_TOKENS"] = str(settings.max_output_tokens)
    env["TMPDIR"] = str(run_dir)
    if code:
        # Commity agenta w przestrzeni projektu; git nigdy nie pyta o hasło.
        env["GIT_AUTHOR_NAME"] = env["GIT_COMMITTER_NAME"] = settings.kod_git_name
        env["GIT_AUTHOR_EMAIL"] = env["GIT_COMMITTER_EMAIL"] = settings.kod_git_email
        env["GIT_TERMINAL_PROMPT"] = "0"
    return env


# --- konfiguracja CLI agenta (deploy/claude) i pliki przebiegu ------------------------------

#: Profile konfiguracji CLI: rozmowa (czat, research, strona) i praca na kodzie.
PROFIL_CZAT = "czat"
PROFIL_KOD = "kod"


def katalog_konfiguracji_cli(settings: Settings) -> Path:
    """Katalog ``deploy/claude`` wydania, z którego działa proces (albo ``NEXUS_CLAUDE_KONFIGURACJA_DIR``)."""
    if settings.claude_konfiguracja_dir is not None:
        return settings.claude_konfiguracja_dir
    return Path(nexus_pakiet.__file__).resolve().parents[2] / "deploy" / "claude"


def profil_konfiguracji(options: RunOptions) -> str:
    return PROFIL_KOD if options.mode == "code" and options.workspace is not None else PROFIL_CZAT


def ustawienia_cli(settings: Settings, profil: str) -> dict[str, Any]:
    """Plik ``--settings`` profilu z wydania (wygenerowany i sprawdzony: ``deploy/claude/generuj.sh``)."""
    plik = katalog_konfiguracji_cli(settings) / f"nexus-{profil}.settings.json"
    dane = json.loads(plik.read_text(encoding="utf-8"))
    dane.pop("$schema", None)
    return dane


def zmienne_cli(settings: Settings, profil: str) -> dict[str, str]:
    """Zmienne procesu CLI z ``deploy/claude/nexus-<profil>.zmienne.txt`` (bez wartości ``<…>``).

    Brak pliku nie zatrzymuje pracy (np. testy bez katalogu wydania) — zostaje sama część
    ustalana przez runner; diagnostyka (``doctor``) zgłasza go jako błąd.
    """
    plik = katalog_konfiguracji_cli(settings) / f"nexus-{profil}.zmienne.txt"
    try:
        wiersze = plik.read_text(encoding="utf-8").splitlines()
    except OSError:
        logger.warning("Brak pliku zmiennych CLI %s", plik)
        return {}
    wynik: dict[str, str] = {}
    for wiersz in wiersze:
        wiersz = wiersz.strip()
        if not wiersz or wiersz.startswith("#") or "=" not in wiersz:
            continue
        nazwa, wartosc = wiersz.split("=", 1)
        if not wartosc.startswith("<"):
            wynik[nazwa.strip()] = wartosc.strip()
    return wynik


def effort_przebiegu(settings: Settings, options: RunOptions) -> str:
    """Effort jawnie według trybu: głos > ``NEXUS_CLAUDE_EFFORT`` > ``claude_effort_tryby``."""
    if options.voice and settings.claude_voice_effort:
        return settings.claude_voice_effort
    if settings.claude_effort:
        return settings.claude_effort
    pary = dict(
        para.split("=", 1)
        for para in (wpis.strip() for wpis in settings.claude_effort_tryby.split(","))
        if "=" in para
    )
    return pary.get(options.mode, "") or pary.get("chat", "")


def _plik_tekstowy(sciezka: Path, *, bez_komentarzy: bool = False) -> str:
    """Treść pliku instrukcji (pusta, gdy go nie ma); komentarze HTML można wyciąć jak w CLAUDE.md."""
    try:
        tekst = sciezka.read_text(encoding="utf-8")
    except OSError:
        return ""
    if bez_komentarzy:
        tekst = re.sub(r"<!--.*?-->", "", tekst, flags=re.DOTALL)
    return tekst.strip()


@dataclass(frozen=True)
class InstrukcjaPrzebiegu:
    """Instrukcja systemowa przebiegu: główna (z granicą cache) i dopisek dla podagentów."""

    glowna: str
    podagent: str
    #: Skróty i rozmiary części — do dziennika przebiegu (sprawdzenie, co dostał agent).
    opis: dict[str, str]


def instrukcja_przebiegu(settings: Settings, options: RunOptions) -> InstrukcjaPrzebiegu:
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
    rdzen, katalog, zmienna = czesci_instrukcji(
        settings.claude_subagents,
        settings.claude_web_tools,
        settings.agenci_max_podagentow,
        gosc=options.gosc,
    )
    zasady = _plik_tekstowy(settings.claude_zasady_serwera, bez_komentarzy=True)
    if not zasady:
        logger.warning(
            "Brak zasad serwera dla Nexusa (%s) — instrukcja bez nich", settings.claude_zasady_serwera
        )
    sekcje = [rdzen.strip()]
    if zasady:
        sekcje.append(zasady)
    if katalog.strip():
        sekcje.append(katalog.strip())
    stala = "\n\n".join(sekcje)
    glowna = f"{stala}\n\n{ZNACZNIK_GRANICY}\n\n{zmienna.strip()}\n"
    podagent = "\n\n".join(sekcja for sekcja in sekcje[1:]) + "\n" if len(sekcje) > 1 else ""

    def skrot(tekst: str) -> str:
        return hashlib.sha256(tekst.encode("utf-8")).hexdigest()[:12] if tekst else "brak"

    opis = {
        "rdzen": f"{len(rdzen)} zn.",
        "zasady": f"{skrot(zasady)} ({len(zasady)} zn.)",
        "katalog": f"{skrot(katalog)} ({len(katalog)} zn.)",
        "stala": skrot(stala),
    }
    return InstrukcjaPrzebiegu(glowna, podagent, opis)


@dataclass(frozen=True)
class PlikiPrzebiegu:
    """Pliki konfiguracji CLI jednego przebiegu w jego katalogu (widocznym w piaskownicy)."""

    katalog: Path

    @property
    def instrukcja(self) -> Path:
        return self.katalog / "instrukcja.txt"

    @property
    def tryb(self) -> Path:
        return self.katalog / "tryb.txt"

    @property
    def podagent(self) -> Path:
        return self.katalog / "podagent.txt"

    @property
    def ustawienia(self) -> Path:
        return self.katalog / "ustawienia.json"

    @property
    def agenci(self) -> Path:
        return self.katalog / "agenci.json"


def ustawienia_przebiegu(
    settings: Settings, options: RunOptions, hooki: Path | None = None, dziedziny: Path | None = None
) -> dict[str, Any]:
    """Plik ``--settings`` profilu ze ścieżką skryptów hooków (``hooki``; bez niej — z wydania).

    ``dziedziny`` — gotowa odpowiedź hooka ``SubagentStart`` z drzewem dziedzin programów
    (``kontekst_podagenta``): podagent nie widzi instrukcji serwera narzędzi, a dziedziny ma znać
    od startu tak jak agent główny, bez wpisywania ich do instrukcji systemowej.
    """
    dane = ustawienia_cli(settings, profil_konfiguracji(options))
    katalog = str((hooki or katalog_konfiguracji_cli(settings) / "hooki").resolve())
    tekst = json.dumps(dane, ensure_ascii=False).replace("<katalog-konfiguracji>/hooki", katalog)
    wynik: dict[str, Any] = json.loads(tekst)
    if dziedziny is not None:
        hook = {"type": "command", "command": f"/usr/bin/cat {dziedziny.resolve()}", "timeout": 10}
        wynik.setdefault("hooks", {}).setdefault("SubagentStart", []).append({"hooks": [hook]})
    return wynik


#: Granica długości opisów narzędzi i instrukcji serwerów MCP w CLI (domyślnie 2048 znaków). Instrukcja
#: serwera narzędzi niesie drzewo dziedzin programów; ucięta na domyślnej granicy gubiła dziedziny
#: z końca listy (model widział 8 z 15).
LIMIT_OPISOW_MCP = 16_000

#: Plik z odpowiedzią hooka ``SubagentStart`` (dziedziny programów dla podagenta) w katalogu hooków.
DZIEDZINY_PODAGENTA = "dziedziny-podagenta.json"


def kontekst_podagenta() -> str:
    """Odpowiedź hooka ``SubagentStart``: drzewo dziedzin programów i wykaz maszyn jako dodatkowy kontekst
    podagenta.

    Pusty napis, gdy katalogu programów nie ma — hooka wtedy nie ma.
    """
    from nexus import programy_serwera

    dziedziny = programy_serwera.wiedza_dla_instrukcji()
    if not dziedziny:
        return ""
    wyjscie = {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": dziedziny}}
    return json.dumps(wyjscie, ensure_ascii=False)


def kopiuj_hooki(settings: Settings, run_dir: Path) -> Path:
    """Skrypty hooków przebiegu obok jego katalogu (``cli-<id>-hooki``), wpuszczane tylko do odczytu.

    Katalog zadania jest w piaskownicy zapisywalny, a katalog wydania nie powinien być w niej
    widoczny — kopia w osobnym katalogu, montowana tylko do odczytu, nie da się podmienić
    poleceniem agenta. Znika razem z katalogiem zadania.
    """
    hooki = run_dir.with_name(f"{run_dir.name}-hooki")
    _remove_tree(hooki)
    hooki.mkdir(parents=True, exist_ok=True)
    # Same treści, bez praw: pliki wydania są tylko do odczytu, a kopia ma dać się usunąć po
    # przebiegu (także przy kolejnej próbie na innym koncie Claude w tym samym przebiegu).
    for plik in sorted((katalog_konfiguracji_cli(settings) / "hooki").iterdir()):
        if plik.is_file():
            shutil.copyfile(plik, hooki / plik.name)
    return hooki


def przygotuj_pliki(
    settings: Settings, options: RunOptions, katalog: Path, hooki: Path | None = None
) -> PlikiPrzebiegu:
    """Zapisuje pliki przebiegu: instrukcję, fragment trybu, dopisek podagentów, ustawienia, agentów."""
    katalog.mkdir(parents=True, exist_ok=True)
    pliki = PlikiPrzebiegu(katalog)
    instrukcja = instrukcja_przebiegu(settings, options)
    pliki.instrukcja.write_text(instrukcja.glowna, encoding="utf-8")
    # Plik zostaje tylko wtedy, gdy przebieg go używa: jego obecność włącza flagę w build_command.
    for zbedny in (pliki.tryb, pliki.podagent, pliki.agenci):
        zbedny.unlink(missing_ok=True)
    tryb = mode_instruction(options.mode)
    if tryb:
        pliki.tryb.write_text(tryb + "\n", encoding="utf-8")
    if settings.claude_subagents and instrukcja.podagent:
        pliki.podagent.write_text(instrukcja.podagent, encoding="utf-8")
    dziedziny: Path | None = None
    kontekst = kontekst_podagenta() if settings.claude_subagents else ""
    if kontekst:
        # W katalogu hooków, montowanym w piaskownicy tylko do odczytu: agent nie podmieni podagentom
        # kontekstu. Bez kopii hooków (wywołanie bez piaskownicy) — w katalogu przebiegu.
        dziedziny = (hooki or katalog) / DZIEDZINY_PODAGENTA
        dziedziny.write_text(kontekst, encoding="utf-8")
    pliki.ustawienia.write_text(
        json.dumps(ustawienia_przebiegu(settings, options, hooki, dziedziny), ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    if settings.claude_subagents:
        pliki.agenci.write_text(
            json.dumps(agent_definitions(settings, options), ensure_ascii=False, indent=1), encoding="utf-8"
        )
    logger.info(
        "Instrukcja przebiegu (%s): %s",
        options.mode,
        ", ".join(f"{klucz}={wartosc}" for klucz, wartosc in instrukcja.opis.items()),
    )
    return pliki


def _korzen_kodu() -> str:
    """Katalog, z którego importuje się pakiet ``nexus`` w tym procesie.

    Serwer MCP uruchamia CLI w przestrzeni użytkownika, więc ``python -m nexus.mcp_server``
    nie znajdzie tam pakietu przy bieżącym katalogu i sięgnąłby po instalację edytowalną
    z venv — czyli po stan roboczy repozytorium, a nie po kod wydania, na którym pracuje
    proces roboczy. Ta ścieżka trafia do ``PYTHONPATH`` serwera, żeby narzędzia i agent
    pochodziły z jednego kodu.
    """
    return str(Path(nexus_pakiet.__file__).resolve().parents[1])


def mcp_config(
    run_id: uuid.UUID,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    gosc: bool = False,
    projekt: Path | None = None,
) -> dict[str, Any]:
    """Konfiguracja serwera MCP narzędzi dla jednego zadania.

    ``NEXUS_OWNER_ID`` wskazuje konto, w którego przestrzeni pracują narzędzia: skrzynka
    pocztowa, chmura i baza wiedzy należą do konta, a nie do serwera. ``NEXUS_KONTO_PROBNE=1``
    mówi narzędziom, że konto jest kontem próbnym (gość) — runner ustala to raz na przebieg.
    ``NEXUS_KATALOG_PROJEKTU`` (sesja modułu Kod) to katalog roboczy sesji — narzędzie ``srodowisko``
    przesyła go do maszyny strefy i tam zwraca wyniki.
    """
    korzen = _korzen_kodu()
    biezaca_sciezka = os.environ.get("PYTHONPATH", "")
    return {
        "mcpServers": {
            MCP_SERVER_NAME: {
                "type": "stdio",
                "command": sys.executable,
                "args": ["-m", "nexus.mcp_server"],
                "env": {
                    "PYTHONPATH": f"{korzen}{os.pathsep}{biezaca_sciezka}".rstrip(os.pathsep),
                    "NEXUS_RUN_ID": str(run_id),
                    "NEXUS_CONVERSATION_ID": str(conversation_id),
                    "NEXUS_OWNER_ID": str(owner_id),
                    **({"NEXUS_KONTO_PROBNE": "1"} if gosc else {}),
                    **({ZMIENNA_KATALOG_PROJEKTU: str(projekt)} if projekt is not None else {}),
                },
            }
        }
    }


def srodowisko_mcp(
    run_id: uuid.UUID,
    conversation_id: uuid.UUID,
    owner_id: uuid.UUID,
    gosc: bool = False,
    projekt: Path | None = None,
) -> dict[str, str]:
    """Środowisko serwera MCP uruchamianego przez most (poza piaskownicą).

    To środowisko serwera, a nie procesu CLI: narzędzia potrzebują bazy danych i magazynu
    plików. ``NEXUS_OWNER_ID`` wskazuje konto, w którego przestrzeni pracują; ``NEXUS_KONTO_PROBNE``
    ustawione na „1” oznacza konto próbne (gościa). Wartość dziedziczona z procesu serwera nie
    może podnieść uprawnień, więc bez gościa zmienna jest zawsze usuwana.
    """
    srodowisko = {
        **os.environ,
        **piaskownica.sekrety_dla_procesu_mcp(),
        "NEXUS_RUN_ID": str(run_id),
        "NEXUS_CONVERSATION_ID": str(conversation_id),
        "NEXUS_OWNER_ID": str(owner_id),
    }
    if gosc:
        srodowisko["NEXUS_KONTO_PROBNE"] = "1"
    else:
        srodowisko.pop("NEXUS_KONTO_PROBNE", None)
    # Katalog projektu podaje wyłącznie runner (sesja Kod); odziedziczonej wartości nie ma.
    srodowisko.pop(ZMIENNA_KATALOG_PROJEKTU, None)
    if projekt is not None:
        srodowisko[ZMIENNA_KATALOG_PROJEKTU] = str(projekt)
    return srodowisko


#: Zmienne, których proces CLI naprawdę potrzebuje w piaskownicy.
#:
#: Wszystko poza tym wykazem zostaje po stronie serwera. Nie ma tu żadnej zmiennej
#: ``NEXUS_*``: konfiguracja instalacji (adres bazy, ścieżki do plików z kluczem Stripe
#: i hasłem chmury) nie jest agentowi do niczego potrzebna, a wypisuje się jednym
#: poleceniem. Serwer narzędzi MCP stoi poza piaskownicą i ma swoje własne środowisko.
#: Zmienne pośrednika sieci (``HTTPS_PROXY``, ``HTTP_PROXY`` i ``NO_PROXY`` na przekaźnik
#: ``127.0.0.1:3128``) dokłada ``piaskownica.polecenie(…, posrednik=…)`` — po tym wykazie,
#: więc nie da się ich odfiltrować, a Claude Code bierze z nich drogę do modelu.
PRZEDROSTKI_CLI = ("CLAUDE_", "ANTHROPIC_", "MCP_", "GIT_", "DISABLE_", "MAX_MCP_")


def srodowisko_cli(env: dict[str, str]) -> dict[str, str]:
    """Środowisko procesu CLI wewnątrz piaskownicy: wykaz podstawowy plus ustawienia CLI."""
    wybrane = {
        nazwa: wartosc
        for nazwa, wartosc in env.items()
        if nazwa.startswith(PRZEDROSTKI_CLI) or nazwa in piaskownica.ZMIENNE_DOZWOLONE
    }
    return piaskownica.srodowisko(wybrane)


def token_potokiem(env: dict[str, str]) -> tuple[dict[str, str], int | None]:
    """Środowisko CLI w piaskownicy z tokenem w potoku zamiast w zmiennej.

    Zmienna środowiska procesu CLI jest w piaskownicy do odczytu z ``/proc/<pid>/environ``
    przez każde polecenie Bash agenta (ten sam użytkownik, ta sama przestrzeń PID). CLI czyta
    token z deskryptora ``CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR`` do końca strumienia i nie
    zapisuje go na dysk, a opróżniony potok nie oddaje już niczego przez ``/proc/<pid>/fd``.
    Zwraca środowisko i koniec potoku do odczytu (``pass_fds``; zamyka wywołujący po starcie).
    """
    srodowisko = dict(env)
    token = srodowisko.pop("CLAUDE_CODE_OAUTH_TOKEN", "")
    if not token:
        return srodowisko, None
    odczyt, zapis = os.pipe()
    try:
        # Token mieści się w buforze potoku, więc zapis nie czeka na czytelnika.
        os.write(zapis, (token + "\n").encode("utf-8"))
    except BaseException:
        os.close(odczyt)
        raise
    finally:
        os.close(zapis)
    srodowisko["CLAUDE_CODE_OAUTH_TOKEN_FILE_DESCRIPTOR"] = str(odczyt)
    return srodowisko, odczyt


def cli_w_piaskownicy(
    settings: Settings,
    command: list[str],
    env: dict[str, str],
    *,
    cwd: Path,
    run_dir: Path,
    katalog_gniazda: Path,
    lacze: posrednik_sieci.Lacze | None,
    dodatkowy_zapis: tuple[Path, ...] = (),
    odczyt_dodatkowy: tuple[Path, ...] = (),
) -> tuple[list[str], dict[str, str], int | None]:
    """Polecenie CLI owinięte w piaskownicę, środowisko samego ``bwrap`` i potok z tokenem.

    Potok (``pass_fds``) zamyka wywołujący po starcie procesu. Środowisko ``bwrap`` jest puste,
    bo proces ``bwrap`` jest w piaskownicy procesem 1 i jego ``/proc/1/environ`` da się odczytać.
    """
    profil = settings.claude_profile_dir.resolve()
    if command and command[0] == settings.claude_bin:
        # Dowiązanie (np. /danaco/uslugi/claude/bin/claude-uslugi) prowadzi do katalogu wersji, a do
        # piaskownicy wchodzi tylko ten katalog (katalog_cli) — w środku CLI startuje spod ścieżki
        # docelowej; inaczej polecenie kończy się kodem 127 (próba 2026-10-02).
        command = [str(sciezka_cli(settings)), *command[1:]]
    # Katalog konfiguracji konta leży w profilu (w środku pusty tmpfs); do zapisu wraca wyłącznie
    # katalog sesji tego konta (CLAUDE_CODE_PROJECT_DIR_NAME) — cudzych rozmów w nim nie ma.
    konfiguracja = Path(env.get("CLAUDE_CONFIG_DIR") or profil).resolve()
    if not konfiguracja.is_relative_to(profil):
        # Katalog spoza profilu nie byłby przykryty tmpfs-em — wtedy zostaje sam profil.
        konfiguracja = profil
    sesje = konfiguracja / "projects" / (env.get("CLAUDE_CODE_PROJECT_DIR_NAME") or "nexus")
    sesje.mkdir(parents=True, exist_ok=True)
    srodowisko_w_srodku, potok = token_potokiem(srodowisko_cli(env))
    # Ścieżka względna wskazywałaby w piaskownicy katalog projektu klienta, a nie tmpfs profilu.
    srodowisko_w_srodku["CLAUDE_CONFIG_DIR"] = str(konfiguracja)
    srodowisko_w_srodku["CLAUDE_CODE_PROJECT_DIR_NAME"] = sesje.name
    try:
        # Blokada i wtyczka Gradle Fluttera do zapisu (``flutter build`` w trybie Kod) — w nowym
        # katalogu zadania, sprzątanym razem z ``run_dir``.
        katalog_sdk = Path(tempfile.mkdtemp(prefix="sdk-", dir=run_dir))
        kopie = piaskownica.zapis_sdk(katalog_sdk)
        srodowisko_w_srodku.update(piaskownica.nakladka_chrome(katalog_sdk / "bin"))
        owiniete = piaskownica.polecenie(
            piaskownica.znajdz_bwrap(),
            command,
            cwd=cwd,
            # Do środka wchodzą wyłącznie zmienne, bez których CLI nie ruszy — konfiguracja
            # Nexusa (adres bazy, ścieżki do plików z kluczami) zostaje po tej stronie progu.
            srodowisko_procesu=srodowisko_w_srodku,
            # Profil jest wspólny dla kont: token, cudze zapisy sesji, kopie edytowanych plików.
            # W środku to pusty tmpfs, a do zapisu wraca wyłącznie katalog sesji tego projektu.
            puste=(profil,),
            zapis=(cwd, sesje, run_dir, katalog_gniazda, *dodatkowy_zapis),
            # Binarka CLI leży zwykle w łańcuchu narzędzi serwera, ale nie musi — bez jej
            # katalogu piaskownica nie miałaby czego uruchomić.
            # Katalog CLI (binarka) i kopia skryptów hooków przebiegu — tylko do odczytu.
            odczyt=(katalog_cli(settings), *odczyt_dodatkowy),
            siec=lacze is None,
            posrednik=lacze,
            pliki=kopie,
        )
    except BaseException:
        if potok is not None:
            os.close(potok)
        raise
    return owiniete, piaskownica.srodowisko_bwrap(), potok


def siec_hosta(settings: Settings) -> bool:
    """Czy proces CLI i terminal modułu Kod dostają sieć hosta — wyjście awaryjne izolacji sieci.

    Domyślnie (``NEXUS_PIASKOWNICA_SIEC=posrednik``) piaskownica nie ma sieci hosta, a internet
    idzie przez pośrednika. Sieć hosta włącza wyłącznie wartość ``host`` — literówka nie może
    otworzyć pętli zwrotnej serwera.
    """
    return settings.piaskownica_siec.strip().lower() == "host"


def sciezka_cli(settings: Settings) -> Path:
    """Binarka Claude Code CLI po rozwiązaniu dowiązań (``NEXUS_CLAUDE_BIN`` bywa dowiązaniem)."""
    return Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve()


def katalog_cli(settings: Settings) -> Path:
    """Katalog z binarką Claude Code CLI (wpuszczany do piaskownicy do odczytu)."""
    return sciezka_cli(settings).parent


def node_bin(settings: Settings) -> str:
    """Node uruchamiający przelotkę MCP w piaskownicy (obok binarki CLI albo z PATH)."""
    obok = Path(shutil.which(settings.claude_bin) or settings.claude_bin).resolve().parent / "node"
    if obok.exists():
        return str(obok)
    return shutil.which("node") or "node"


def piaskownica_wlaczona(settings: Settings) -> bool:
    """Czy proces CLI ma wystartować w piaskownicy (ustawienie + sprawność ``bwrap``)."""
    if not settings.agent_piaskownica:
        return False
    if not piaskownica.dostepna():
        logger.warning(
            "Piaskownica agenta wyłączona: bwrap nie działa. Agent i terminal Kod kont klientów "
            "odmawiają pracy, właściciel instalacji pracuje bez piaskownicy i widzi pliki serwera — "
            "zainstaluj bubblewrap i sprawdź sysctl kernel.apparmor_restrict_unprivileged_userns (= 0)."
        )
        return False
    return True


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
    """Definicja podagenta ``pomocnik`` (``--agents``): narzędzia sesji bez zlecania dalej."""
    from nexus.tools import registry

    tools = [f"{MCP_PREFIX}{name}" for name in registry.agent_names()]
    tools += [tool for tool in session_tools(settings, options) if tool not in ("Agent", "Workflow")]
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


def build_command(
    settings: Settings,
    mcp_config_path: Path,
    session_id: str,
    resume: bool,
    voice: bool = False,
    options: RunOptions | None = None,
    pliki: PlikiPrzebiegu | None = None,
) -> list[str]:
    """Polecenie ``claude -p`` (treść zadania przekazywana na stdin).

    Wszystko, co wiąże agenta, idzie mechanizmami CLI: instrukcja i fragment trybu w plikach
    (``--system-prompt-file`` z granicą cache, ``--append-system-prompt-file``), dopisek dla
    podagentów, plik ``--settings`` profilu (``deploy/claude``), definicje podagentów w pliku,
    jawny tryb uprawnień i effort. Instrukcja jest budowana przy każdym żądaniu
    (``--system-prompt-snapshot off``), więc wznowiona rozmowa dostaje bieżącą treść. Pliki
    przebiegu zapisuje ``przygotuj_pliki`` (bez ``pliki`` — tutaj, obok ``mcp_config_path``).
    """
    options = options or RunOptions(voice=voice)
    if pliki is None:
        pliki = przygotuj_pliki(settings, options, mcp_config_path.parent)
    tools = session_tools(settings, options)
    code = "Bash" in tools
    allowed = [*ALLOWED_TOOLS, *(tool for tool in tools if tool in ("Agent", "Workflow", *WEB_TOOLS))]
    enabled = set(tools) | (AGENT_TOOLS if "Agent" in tools else set())
    disallowed = [tool for tool in DISALLOWED_TOOLS if tool not in enabled]
    if "Agent" in tools:
        disallowed += AGENT_DENY
    if code:
        # Polecenia Bash zatwierdza hook zgody z ustawień profilu kod (deploy/claude/hooki);
        # reguły niżej to pas bezpieczeństwa — granicą jest piaskownica Nexusa.
        disallowed += CODE_BASH_DENY
    command = [
        settings.claude_bin,
        "-p",
        # Wejście jako strumień wiadomości: pierwsza otwiera zadanie, kolejne to dopiski
        # z czasu pracy (``nexus.dopiski``); echo mówi, kiedy agent je odebrał.
        "--input-format",
        "stream-json",
        "--replay-user-messages",
        "--output-format",
        "stream-json",
        "--verbose",
        "--include-partial-messages",
        "--include-hook-events",
        "--model",
        settings.claude_model,
        "--system-prompt-file",
        str(pliki.instrukcja),
        # Instrukcja z plików przy każdym żądaniu, także we wznowionej rozmowie (nowa instrukcja,
        # zasady, lista programów); niezmieniona treść trafia w cache jak dotąd.
        "--system-prompt-snapshot",
        "off",
        "--mcp-config",
        str(mcp_config_path),
        "--strict-mcp-config",
        *BEZ_USTAWIEN_Z_PLIKOW,
        "--settings",
        str(pliki.ustawienia),
        "--tools",
        ",".join(tools),
        "--allowed-tools",
        *allowed,
        "--disallowed-tools",
        *disallowed,
        # Tryb jawny w każdym przebiegu (także przy --resume): bez niego -p startuje w „auto”.
        "--permission-mode",
        "acceptEdits" if code else "dontAsk",
        # Bez hosta uprawnień: wszystko, co wymagałoby zgody, jest odrzucane.
        "--permission-prompts",
        "none",
    ]
    if pliki.tryb.is_file():
        command += ["--append-system-prompt-file", str(pliki.tryb)]
    if settings.claude_subagents:
        command += ["--agents", str(pliki.agenci), "--forward-subagent-text"]
        if pliki.podagent.is_file():
            command += ["--append-subagent-system-prompt-file", str(pliki.podagent)]
    if settings.claude_fallback_model and settings.claude_fallback_model != settings.claude_model:
        command += ["--fallback-model", settings.claude_fallback_model]
    effort = effort_przebiegu(settings, options)
    if effort:
        command += ["--effort", effort]
    if settings.claude_max_turns > 0:
        command += ["--max-turns", str(settings.claude_max_turns)]
    command += ["--resume", session_id] if resume else ["--session-id", session_id]
    return command


def strip_images(content: Any) -> Any:
    """Treść wyniku narzędzia bez danych obrazów (do zapisu w historii)."""
    if not isinstance(content, list):
        return content
    stripped = []
    for part in content:
        if isinstance(part, dict) and part.get("type") == "image":
            stripped.append({"type": "text", "text": "[podgląd obrazu]"})
        else:
            stripped.append(part)
    return stripped


def truncate_content(content: Any, limit: int = BUILTIN_RESULT_CHARS) -> Any:
    """Skraca długie wyniki narzędzi wbudowanych (np. treść odczytanego pliku) przed zapisem."""
    if isinstance(content, str):
        return content if len(content) <= limit else content[:limit] + "…"
    if isinstance(content, list):
        return [
            {**part, "text": truncate_content(part["text"], limit)}
            if isinstance(part, dict) and isinstance(part.get("text"), str)
            else part
            for part in strip_images(content)
        ]
    return content


def result_text(block: dict[str, Any]) -> str:
    """Tekst bloku ``tool_result`` (pierwsza część tekstowa albo cały napis)."""
    content = block.get("content")
    if isinstance(content, str):
        return content
    return "\n".join(
        part.get("text", "")
        for part in content or []
        if isinstance(part, dict) and part.get("type") == "text"
    )


#: Pola wyniku narzędzia, które trafiają do czatu obok podsumowania (kod odmowy i cel przejścia do planów).
POLA_ODMOWY = ("kod", "plany")
KOD_ODMOWY_GOSCIA = "gosc"


def dane_odmowy(block: dict[str, Any]) -> dict[str, str] | None:
    """Kod i cel przejścia z wyniku odmowy dla konta próbnego (``browser_*``), inaczej ``None``.

    Czat pokazuje przy takim kroku przycisk „Zobacz plany”; reszta wyniku zostaje po stronie serwera.
    """
    try:
        payload = json.loads(result_text(block))
    except (json.JSONDecodeError, TypeError):
        return None
    wynik = payload.get("result") if isinstance(payload, dict) else None
    if not isinstance(wynik, dict) or wynik.get("kod") != KOD_ODMOWY_GOSCIA:
        return None
    return {pole: str(wynik[pole]) for pole in POLA_ODMOWY if isinstance(wynik.get(pole), str)}


def parse_tool_result(block: dict[str, Any]) -> tuple[str, list[dict[str, Any]]]:
    """Podsumowanie i pliki wynikowe z bloku ``tool_result`` narzędzia Nexusa."""
    content = block.get("content")
    if isinstance(content, str):
        text = content
    else:
        text = next(
            (
                part.get("text", "")
                for part in content or []
                if isinstance(part, dict) and part.get("type") == "text"
            ),
            "",
        )
    if block.get("is_error"):
        return text.removeprefix("Błąd: ").strip()[:2000], []
    try:
        payload = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return text[:2000], []
    if not isinstance(payload, dict):
        return text[:2000], []
    files = [
        {
            "id": item["file_id"],
            "name": item.get("name", ""),
            "mime": item.get("mime", ""),
            "size": item.get("size_bytes", 0),
        }
        for item in payload.get("output_files") or []
        if isinstance(item, dict) and item.get("file_id")
    ]
    return str(payload.get("summary") or "")[:2000], files


def builtin_summary(name: str, block: dict[str, Any]) -> str:
    """Krótki opis wyniku narzędzia wbudowanego CLI (bez przepisywania całej treści)."""
    text = result_text(block).strip()
    if block.get("is_error"):
        return re.sub(r"</?tool_use_error>", "", text)[:500] or "Błąd narzędzia"
    lines = [line for line in text.splitlines() if line.strip()]
    if name == "Read":
        return f"Odczytano {len(lines)} wierszy"
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return "Zapisano zmiany"
    if name in ("Glob", "Grep"):
        if not lines or lines[0].lower().startswith("no "):
            return "Brak wyników"
        return f"Wyników: {len(lines)}"
    if name == "WebFetch":
        return "Odczytano stronę"
    if name == "WebSearch":
        return "Wyszukano w sieci"
    if name == "Bash":
        return "\n".join(lines[-6:])[-600:] or "Wykonano"
    return (lines[0] if lines else "")[:300]


def agent_output(text: str) -> str:
    """Wynik podagenta bez metadanych CLI (identyfikator agenta, zużycie)."""
    text = re.sub(r"<usage>.*?</usage>", "", text, flags=re.DOTALL)
    lines = [line for line in text.splitlines() if not line.strip().lower().startswith("agentid:")]
    return "\n".join(lines).strip()[:2000]


def friendly_error(text: str) -> str:
    """Komunikat błędu pokazywany użytkownikowi.

    Użytkownik ma widzieć wyłącznie to, co dotyczy jego konta. Stan kont silnika, ich limity
    i sposób logowania są sprawą operatora: trafiają do dziennika, nie na ekran. Inaczej
    tester zamiast „spróbuj za chwilę” dostaje informację, ile zostało cudzego limitu.
    """
    lowered = text.lower()
    if any(pattern in lowered for pattern in LIMIT_PATTERNS):
        return "Usługa jest chwilowo przeciążona. Zadanie można ponowić za kilka minut."
    if any(pattern in lowered for pattern in AUTH_PATTERNS):
        return "Usługa jest chwilowo niedostępna. Pracujemy nad przywróceniem jej działania."
    return "Zadanie nie zostało ukończone. Spróbuj ponownie; jeśli wróci, napisz do nas."


def input_preview(raw: Any) -> dict[str, Any]:
    """Skrócony opis parametrów narzędzia do wyświetlenia w interfejsie."""
    if not isinstance(raw, dict):
        return {}
    preview: dict[str, Any] = {}
    for key, value in raw.items():
        text = json.dumps(value, ensure_ascii=False)
        preview[key] = value if len(text) <= 200 else text[:200] + "…"
    return preview


def rate_limit_warning(info: dict[str, Any]) -> str:
    """Ostrzeżenie o wyczerpywaniu limitu konta (pusty napis, gdy daleko do limitu)."""
    windows = info.get("unifiedWindows") if isinstance(info.get("unifiedWindows"), dict) else {}
    labels = {"five_hour": "5-godzinnego", "seven_day": "tygodniowego"}
    worst: tuple[float, str, Any] | None = None
    for key, window in windows.items():
        if not isinstance(window, dict):
            continue
        try:
            utilization = float(window.get("utilization") or 0)
        except (TypeError, ValueError):
            continue
        if worst is None or utilization > worst[0]:
            worst = (utilization, labels.get(key, key), window.get("resetsAt"))
    status = str(info.get("status") or "allowed")
    if status != "allowed" and worst is None:
        return "Konto Claude osiągnęło limit użycia – zadania mogą czekać na odnowienie limitu."
    if worst is None or (worst[0] < RATE_LIMIT_WARN and status == "allowed"):
        return ""
    reset = ""
    if isinstance(worst[2], int | float):
        reset = f" (odnowienie: {_local_time(worst[2])})"
    return f"Wykorzystano {round(worst[0] * 100)}% limitu {worst[1]} konta Claude{reset}."


def _local_time(timestamp: float) -> str:
    moment = datetime.fromtimestamp(timestamp, UTC)
    with contextlib.suppress(Exception):
        from zoneinfo import ZoneInfo

        moment = moment.astimezone(ZoneInfo("Europe/Warsaw"))
    return moment.strftime("%d.%m %H:%M")


@dataclass
class _Buffer:
    """Łączy drobne fragmenty tekstu w większe zdarzenia (mniej zapisów w bazie)."""

    kind: str
    parts: list[str] = field(default_factory=list)
    last_flush: float = field(default_factory=time.monotonic)


@dataclass
class _Call:
    """Trwające wywołanie narzędzia (także podagenta) w przebiegu."""

    call_id: int
    name: str
    started: float
    parent: str | None = None
    mcp: bool = False
    agent: bool = False
    background: bool = False
    files: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class _RunState:
    """Stan tłumaczenia strumienia CLI na zdarzenia jednego przebiegu."""

    run_id: uuid.UUID
    conversation_id: uuid.UUID
    owner_id: uuid.UUID = ADMIN_OWNER
    text: _Buffer = field(default_factory=lambda: _Buffer("text.delta"))
    thinking: _Buffer = field(default_factory=lambda: _Buffer("thinking.delta"))
    calls: dict[str, _Call] = field(default_factory=dict)
    session_id: str = ""
    result: dict[str, Any] | None = None
    results: list[dict[str, Any]] = field(default_factory=list)
    model: str = ""
    voice: bool = False
    init_seen: bool = False
    limit_warned: bool = False
    # Wejście CLI w trybie stream-json (dopiski z czasu pracy, ``nexus.dopiski``).
    wejscie: asyncio.StreamWriter | None = None
    wejscie_zamkniete: bool = False
    zamek_wejscia: asyncio.Lock = field(default_factory=asyncio.Lock)
    prompt_potwierdzony: bool = False
    #: Dopiski wpisane na wejście, na których echo jeszcze czekamy: (id wiadomości, treść).
    w_drodze: deque[tuple[int, str]] = field(default_factory=deque)
    #: Czy w tle trwają zadania CLI (podagenci, polecenia w tle) — po nich przyjdzie nowa tura.
    tlo: bool = False
    #: Ostatnia tura skończyła się wynikiem, a nowa jeszcze nie ruszyła.
    po_wyniku: bool = False
    ostatnie_zdarzenie: float = field(default_factory=time.monotonic)
    #: Zużycie wywołań modelu w trwającej turze (id odpowiedzi → usage); wynik tury je zastępuje.
    zuzycie_tury: dict[str, dict[str, Any]] = field(default_factory=dict)
    #: Konto, z którego schodzą kredyty (w grupie — założyciela); ustala je strażnik.
    konto: uuid.UUID | None = None
    #: Powód zatrzymania przez strażnika („kredyty”, „pulap”, „bezczynnosc”).
    powod_konca: str = ""
    #: Ile kredytów może zużyć ten przebieg (``platnosci.pulapy``; 0 = bez pułapu).
    pulap: int = 0
    #: Konto Claude bieżącej próby (``nexus.agent.konta``) i konta wypróbowane w przebiegu.
    konto_claude: str = ""
    konta_wyprobowane: set[str] = field(default_factory=set)
    #: Tryb rozmowy (lista poleceń „/” zależy od trybu).
    tryb: str = "chat"
    #: Wysłano żądanie przerwania tury (anulowanie, zatrzymanie, restart, limit czasu).
    przerwanie: bool = False
    #: Polski komunikat zamiast odpowiedzi lokalnego polecenia CLI (np. po /compact).
    potwierdzenie: str = ""
    #: Kontekst głównego agenta po ostatnim wywołaniu modelu (wejście z cache) — dla /context.
    kontekst: int = 0


class AgentRunner:
    """Wykonuje przebiegi agenta przez Claude Code CLI."""

    def __init__(self, settings: Settings, database: Database, events: EventBus | None = None) -> None:
        self._settings = settings
        self._db = database
        self._events = events or EventBus(settings.redis_url)
        self._shutdown = asyncio.Event()
        # Koszt trwających przebiegów na konto rozliczeniowe: saldo schodzi dopiero po
        # przebiegu, więc strażnik każdego z nich musi widzieć, co zużywają pozostałe.
        self._w_toku: dict[uuid.UUID, dict[uuid.UUID, int]] = {}

    def interrupt_all(self) -> None:
        """Przerywa wszystkie trwające przebiegi (zatrzymanie procesu roboczego)."""
        self._shutdown.set()

    # --- zdarzenia i zapis -----------------------------------------------------------------

    async def emit(self, run_id: uuid.UUID, event_type: str, data: dict[str, Any]) -> None:
        """Zapisuje zdarzenie przebiegu (odczytywane strumieniowo przez API)."""
        async with self._db.session() as session:
            session.add(RunEvent(run_id=run_id, type=event_type, data=data))
        await self._events.notify(run_id)

    async def _flush(self, run_id: uuid.UUID, buffer: _Buffer, force: bool = False) -> None:
        if not buffer.parts:
            return
        if force or time.monotonic() - buffer.last_flush >= TEXT_FLUSH_SECONDS:
            text = "".join(buffer.parts)
            buffer.parts.clear()
            buffer.last_flush = time.monotonic()
            await self.emit(run_id, buffer.kind, {"text": text})

    async def _flush_all(self, state: _RunState) -> None:
        await self._flush(state.run_id, state.text, force=True)
        await self._flush(state.run_id, state.thinking, force=True)

    async def _append(
        self, state: _RunState, role: str, kind: str, content: list[dict[str, Any]], meta: dict[str, Any]
    ) -> None:
        async with self._db.session() as session:
            session.add(
                Message(
                    conversation_id=state.conversation_id,
                    run_id=state.run_id,
                    role=role,
                    kind=kind,
                    content=content,
                    meta=meta,
                )
            )

    # --- przebieg --------------------------------------------------------------------------

    async def execute(self, run_id: uuid.UUID) -> None:
        """Wykonuje przebieg do końca; stan końcowy zapisuje w bazie."""
        async with self._db.session() as session:
            run = await session.get(Run, run_id)
            if run is None:
                return
            conversation = await session.get(Conversation, run.conversation_id)
            # Treść zadania to wszystkie jego zwykłe wiadomości: w kolejce może ich przybyć
            # kilka (dopisane, zanim ruszyło, albo przeniesione z poprzedniego zadania).
            # Dopiski z czasu pracy idą osobno, na wejście CLI.
            prompt_messages = [
                message
                for message in (
                    await session.scalars(
                        select(Message)
                        .where(Message.run_id == run_id, Message.kind == "user")
                        .order_by(Message.id)
                    )
                ).all()
                if dopiski.stan(message) is None
            ]
        prompt_message = prompt_messages[0] if prompt_messages else None
        state = _RunState(run_id, run.conversation_id)
        state.owner_id = conversation.owner_id if conversation else ADMIN_OWNER
        state.voice = bool(prompt_message is not None and (prompt_message.meta or {}).get("voice"))
        meta = (conversation.meta if conversation else None) or {}
        mode = conversation_mode(meta)
        usage: dict[str, Any] = {}
        status, error_text = "done", ""
        powod_konca = ""
        odmowa = False
        wznowienie = False
        # Zadanie bez CLI (same polecenia „/”, na które odpowiada Nexus) nie kosztuje nic.
        bez_cli = False
        # Konto próbne może mieć krótszy limit czasu zadania (NEXUS_GOSC_RUN_TIMEOUT_*).
        # Wynik „gość” liczy się raz na przebieg: limit czasu, podpowiedź systemowa i serwer MCP.
        gosc = await pulapy.czy_gosc(self._db, state.owner_id)
        timeout = run_timeout_minutes(self._settings, mode, gosc)
        # Limit liczy się od pierwszego startu: powrót do kolejki po restarcie go nie odnawia.
        pozostalo_s = timeout * 60 - _sekundy_od(run.started_at)
        await self.emit(run_id, "run.started", {"mode": mode} if mode != "chat" else {})
        try:
            if pozostalo_s <= 0:
                raise RunTimedOut
            options = self._options(mode, meta, state.voice, state.owner_id, gosc)
            state.tryb = mode
            if run.wznowienia:
                prompt = PROMPT_WZNOWIENIA
            else:
                prompt = await self._tresc_dla_cli(state, prompt_messages)
            # Wiadomość mogła być wyłącznie poleceniem, na które odpowiada Nexus — CLI nie startuje.
            bez_cli = not prompt
            if prompt:
                await self._run_cli_na_kontach(state, conversation, prompt, options, pozostalo_s)
            result = state.result or {}
            if state.potwierdzenie and not result.get("is_error"):
                # Polecenie lokalne CLI (np. /compact) skończyło się bez komunikatu — Nexus mówi, co zrobił.
                await self.emit(run_id, "text.block", {})
                await self.emit(run_id, "text.delta", {"text": state.potwierdzenie})
                await self._append(
                    state, "assistant", "assistant", [{"type": "text", "text": state.potwierdzenie}], {}
                )
                state.potwierdzenie = ""
            if result.get("is_error") or result.get("subtype", "success") != "success":
                status = "failed"
                error_text = _result_error(result)
        except RunCancelled:
            status, error_text = "cancelled", "Zadanie anulowane."
        except RunTimedOut:
            status = "failed"
            error_text = f"Zadanie przekroczyło limit czasu ({_czas_slownie(timeout * 60)})."
        except RunInterrupted:
            if run.wznowienia < self._settings.run_resume_max:
                # Restart procesu roboczego (np. wydanie): przebieg wraca do kolejki i po starcie
                # kontynuuje tę samą sesję CLI, zamiast przepaść w połowie pracy.
                wznowienie = True
                status, error_text = "queued", ""
            else:
                status, error_text = "failed", "Zadanie przerwane (restart procesu roboczego)."
        except RunZatrzymany as zatrzymanie:
            powod_konca = zatrzymanie.powod
            if zatrzymanie.powod == "kredyty":
                status, error_text = "failed", (
                    "Skończyły się kredyty – zadanie zatrzymane. Doładuj konto w ciągu "
                    f"{self._settings.sesja_po_kredytach_h} h i napisz w tej rozmowie, "
                    "a praca wznowi się z pełnym kontekstem."
                )
            elif zatrzymanie.powod == "pulap":
                status, error_text = "failed", (
                    "Zadanie osiągnęło górną granicę pracy jednego zadania w Twoim planie i zostało "
                    "zatrzymane. Napisz w tej rozmowie, co dalej — kolejne zadanie zacznie od "
                    "miejsca, w którym przerwano."
                )
            elif state.po_wyniku:
                # Odpowiedź była gotowa, w tle stały już tylko procesy — praca skończona.
                status, error_text = "done", ""
            else:
                status, error_text = "failed", (
                    f"Agent nie pracował od {_czas_slownie(self._settings.run_idle_s)} – zadanie "
                    "zatrzymane razem z procesami uruchomionymi w tle."
                )
        except BrakPiaskownicy as error:
            # Zadanie nie ruszyło: powód trafia do użytkownika wprost, a naliczać nie ma czego.
            status, error_text, odmowa = "failed", str(error), True
            logger.warning(
                "Przebieg %s: konto %s bez piaskownicy — agent odmówił pracy", run_id, state.owner_id
            )
        except CliFailure as error:
            # Błąd zlecenia mówi użytkownikowi, co poprawić — zostaje bez zmian.
            status, error_text = "failed", (
                str(error) if isinstance(error, BladZlecenia) else friendly_error(str(error))
            )
            logger.error("Błąd CLI w przebiegu %s: %s", run_id, str(error)[-2000:])
        except Exception:  # noqa: BLE001 - błąd przebiegu raportowany w interfejsie
            # Treść wyjątku zostaje w dzienniku, nie na ekranie: bywa w niej ścieżka na
            # serwerze, fragment zapytania do bazy albo nazwa pliku producenta — rzeczy,
            # których użytkownik nie powinien widzieć i tak czy tak nic mu nie mówią.
            # Na ekran idzie zdanie, które da się przeczytać, i skrót identyfikatora
            # przebiegu, po którym da się znaleźć wpis w dzienniku.
            status = "failed"
            error_text = (
                "Coś poszło nie tak po naszej stronie — zadanie nie zostało wykonane. "
                f"Spróbuj jeszcze raz; jeśli wróci, podaj przy zgłoszeniu numer {str(run_id)[:8]}."
            )
            logger.exception("Błąd przebiegu %s", run_id)
        # Poza blokiem `try`: anulowany, przerwany albo ucięty limitem przebieg też płaci
        # za żetony, które zdążył zużyć, łącznie z niedokończoną turą.
        usage = _zuzycie_przebiegu(state)
        async with self._db.session() as session:
            istnieje = await session.scalar(select(Run.id).where(Run.id == run_id))
        if istnieje is None:
            # Przebieg usunięty w trakcie pracy: nie ma czego zamykać, zapisywać ani naliczać.
            logger.info("Przebieg %s usunięty w trakcie pracy — agent zatrzymany", run_id)
            self._zwolnij_koszt(state)
            return
        await self._close_open_calls(state, status)
        async with self._db.session() as session:
            # Ta sama blokada wiersza, którą bierze API, dopisując wiadomość do trwającej
            # pracy: dopisek zapisany w chwili kończenia trafia do przeniesienia albo — gdy
            # zadanie jest już zamknięte — API zakłada dla niego nowe zadanie.
            await session.scalar(select(Run.id).where(Run.id == run_id).with_for_update())
            wartosci: dict[str, Any] = {
                "status": status,
                "error": error_text,
                "usage": usage,
                "finished_at": utcnow(),
                "powod_konca": powod_konca or None,
            }
            if wznowienie:
                # Dopiski zostają przy przebiegu: wznowiony przebieg dostarczy je na wejście CLI.
                # `heartbeat_at` to tu chwila powrotu do kolejki (diagnostyka liczy od niej czekanie).
                wartosci.update(
                    finished_at=None, worker_id="", heartbeat_at=utcnow(), wznowienia=run.wznowienia + 1
                )
            await session.execute(update(Run).where(Run.id == run_id).values(**wartosci))
            nastepne = (
                None
                if wznowienie
                else await dopiski.przenies_nieodebrane(session, run_id, state.conversation_id)
            )
        if nastepne is not None:
            logger.info("Przebieg %s: nieodebrane dopiski przechodzą do zadania %s", run_id, nastepne)
            await self._events.notify_queue()
        # Praca jest już wykonana, więc naliczamy ją także wtedy, gdy przebieg padł:
        # model i narzędzia zużyły czas maszyny niezależnie od wyniku. Anulowanie przez
        # użytkownika też kosztuje tyle, ile zdążyło policzyć. Odmowa bez piaskownicy nie
        # uruchomiła niczego, więc nie kosztuje nic.
        saldo_po = None
        try:
            async with self._db.session() as session:
                uzyte_narzedzia = list(
                    (await session.scalars(select(ToolCall.name).where(ToolCall.run_id == run_id))).all()
                )
            koszt = 0 if odmowa or bez_cli else kredyty.koszt_przebiegu(usage, uzyte_narzedzia)
            # Praca członka grupy schodzi z puli założyciela; poza grupą — z własnej.
            konto = await konto_rozliczeniowe(self._db, state.owner_id)
            saldo_po = await kredyty.obciaz(self._db, konto, koszt, run_id, usage)
        except Exception:  # noqa: BLE001 - brak naliczenia nie może przerwać zamknięcia przebiegu
            logger.exception("Nie udało się naliczyć kredytów za przebieg %s", run_id)
        finally:
            self._zwolnij_koszt(state)
        if wznowienie:
            # Bez zdarzenia końcowego i powiadomienia: praca trwa dalej po starcie procesu.
            logger.info(
                "Przebieg %s wraca do kolejki po restarcie procesu roboczego (wznowienie %d)",
                run_id,
                run.wznowienia + 1,
            )
            return
        final_type = {"done": "run.completed", "cancelled": "run.cancelled"}.get(status, "run.failed")
        await self.emit(
            run_id,
            final_type,
            {"error": error_text, "usage": usage, **({"saldo": saldo_po} if saldo_po is not None else {})},
        )
        async with self._db.session() as session:
            rozmowa = await session.get(Conversation, run.conversation_id)
        # Powiadomienie push pokazuje tytuł na ekranie blokady — rozmowa incognito go nie ujawnia.
        title = incognito.tytul(rozmowa) if rozmowa is not None else ""
        await self._events.notify_finished(run_id, run.conversation_id, status, title)
        logger.info(
            "Przebieg %s (%s): %s | model: %s | tury: %s | tokeny wej.: %s (cache: %s) | wyj.: %s",
            run_id,
            mode,
            status,
            state.model or "-",
            usage.get("num_turns", "-"),
            usage.get("input_tokens", "-"),
            usage.get("cache_read_input_tokens", "-"),
            usage.get("output_tokens", "-"),
        )

    async def _tresc_dla_cli(self, state: _RunState, wiadomosci: list[Message]) -> str:
        """Treść zadania dla CLI po przejściu wiadomości przez listę poleceń „/” (``polecenia``).

        Polecenie zablokowane, nieznane albo zastąpione odpowiedzią Nexusa nie trafia do CLI —
        klient dostaje odpowiedź od razu. Pusty wynik: nic nie zostało dla agenta.
        """
        if not wiadomosci:
            _prompt_text(None)
        teksty: list[str] = []
        for wiadomosc in wiadomosci:
            decyzja = polecenia.rozpoznaj(_tekst_wiadomosci(wiadomosc), state.tryb)
            if decyzja.do_cli is None:
                await self._odpowiedz_na_polecenie(state, decyzja)
                continue
            if decyzja.polecenie is not None:
                logger.info("Przebieg %s: polecenie /%s do CLI", state.run_id, decyzja.polecenie.nazwa)
                if not teksty and decyzja.polecenie.potwierdzenie:
                    state.potwierdzenie = decyzja.polecenie.potwierdzenie
            teksty.append(_z_glosem(wiadomosc, decyzja.do_cli))
        return "\n\n".join(teksty)

    async def _odpowiedz_na_polecenie(self, state: _RunState, decyzja: polecenia.Decyzja) -> None:
        """Odpowiedź Nexusa na polecenie „/” bez udziału CLI: zdarzenia czatu i wpis w historii."""
        nazwa = decyzja.polecenie.nazwa if decyzja.polecenie is not None else decyzja.nazwa
        if decyzja.lokalne:
            tekst = await polecenia.odpowiedz_lokalna(
                self._db, decyzja, state.conversation_id, state.owner_id, state.tryb, biezacy=state.run_id
            )
        else:
            tekst = decyzja.odpowiedz
        stan = decyzja.polecenie.stan if decyzja.polecenie is not None else "nieznane"
        logger.info("Przebieg %s: polecenie /%s (%s) — odpowiedź Nexusa, bez CLI", state.run_id, nazwa, stan)
        await self.emit(state.run_id, "text.block", {})
        await self.emit(state.run_id, "text.delta", {"text": tekst})
        await self._append(
            state,
            "assistant",
            "assistant",
            [{"type": "text", "text": tekst}],
            {"polecenie": nazwa, "stan": stan},
        )

    def _options(
        self, mode: str, meta: dict[str, Any], voice: bool, owner: uuid.UUID, gosc: bool = False
    ) -> RunOptions:
        workspace = None
        if mode == "code":
            # Projekt musi należeć do konta rozmowy — API to sprawdza, ale tu agent dostaje
            # powłokę w katalogu projektu, więc kontrola stoi także w miejscu wykonania.
            name = str(meta.get("workspace") or "")
            try:
                workspace = projekt_konta(self._settings, name, owner)
            except WorkspaceError as blad:
                raise BladZlecenia(str(blad)) from blad
            if workspace is None:
                raise BladZlecenia(f"projekt „{name}” nie istnieje w module Kod")
            # Sesja z osobnym drzewem roboczym (7.6) pracuje w nim, nie w katalogu projektu –
            # dwie sesje w jednym projekcie nie dzielą wtedy katalogu roboczego.
            try:
                drzewo = sesje_kodu.sciezka_drzewa(workspace, meta)
            except sesje_kodu.SesjaError as blad:
                raise BladZlecenia(str(blad)) from blad
            if drzewo is not None:
                return RunOptions(
                    mode=mode,
                    workspace=drzewo,
                    voice=voice,
                    git_projektu=workspace.resolve() / ".git",
                    gosc=gosc,
                )
        return RunOptions(mode=mode, workspace=workspace, voice=voice, gosc=gosc)

    async def _przyklej_konto(self, state: _RunState, nazwa: str) -> None:
        """Zapamiętuje konto Claude rozmowy (``Conversation.meta["konto_claude"]``).

        Kolejna tura wraca na to samo konto, dopóki nie odpoczywa po limicie albo błędzie
        logowania: rozmowa nie skacze między kontami (każde przeniesienie to odczyt historii
        bez cache u nowego konta). Nazwa konta zostaje po stronie serwera — API jej nie oddaje.
        """
        async with self._db.session() as session:
            rozmowa = await session.get(Conversation, state.conversation_id, with_for_update=True)
            if rozmowa is None or (rozmowa.meta or {}).get(KLUCZ_KONTA_ROZMOWY) == nazwa:
                return
            rozmowa.meta = {**(rozmowa.meta or {}), KLUCZ_KONTA_ROZMOWY: nazwa}

    async def _session_for(
        self, state: _RunState, conversation: Conversation | None
    ) -> tuple[str, bool, str]:
        """Identyfikator sesji CLI, czy wznawiać, oraz ewentualne streszczenie historii."""
        existing = conversation.claude_session_id if conversation else None
        # Zapis sesji ze starego układu (wspólny katalog kont) przechodzi do katalogu konta,
        # który jako jedyny jest widoczny w piaskownicy — rozmowa wznawia się bez utraty kontekstu.
        if existing and przenies_sesje(self._settings.claude_profile_dir, existing, state.owner_id):
            return existing, True, ""
        session_id = str(uuid.uuid4())
        digest = await self._history_digest(state) if existing else ""
        if existing:
            # Zapis sesji CLI zniknął: rozmowa dostaje streszczenie zamiast pełnego kontekstu.
            # Bez tego wpisu degradacja przechodzi bez śladu, bo nie jest błędem.
            logger.warning(
                "Przebieg %s: brak zapisu sesji CLI %s w %s — kontekst zastąpiony streszczeniem (%s znaków)",
                state.run_id,
                existing,
                self._settings.claude_profile_dir,
                len(digest),
            )
            await self.emit(
                state.run_id,
                "notice",
                {"text": "Zapis poprzedniej sesji wygasł — pracuję na streszczeniu wcześniejszej rozmowy."},
            )
        async with self._db.session() as session:
            await session.execute(
                update(Conversation)
                .where(Conversation.id == state.conversation_id)
                .values(claude_session_id=session_id)
            )
        return session_id, False, digest

    async def _history_digest(self, state: _RunState) -> str:
        """Streszczenie wcześniejszych tur, gdy zapis sesji CLI nie jest już dostępny."""
        async with self._db.session() as session:
            rows = (
                await session.scalars(
                    select(Message)
                    .where(
                        Message.conversation_id == state.conversation_id,
                        Message.run_id != state.run_id,
                        Message.kind.in_(("user", "assistant")),
                    )
                    .order_by(Message.id.desc())
                    .limit(HISTORY_DIGEST_MESSAGES)
                )
            ).all()
        lines = []
        for row in reversed(rows):
            text = " ".join(
                block.get("text", "")
                for block in row.content
                if isinstance(block, dict) and block.get("type") == "text"
            ).strip()
            if text:
                who = "Użytkownik" if row.kind == "user" else "Asystent"
                lines.append(f"{who}: {text[:HISTORY_DIGEST_CHARS]}")
        if not lines:
            return ""
        return (
            "[Wcześniejsza część tej rozmowy – streszczenie]\n"
            + "\n\n".join(lines)
            + "\n[Koniec streszczenia]\n\n"
        )

    async def _run_cli_na_kontach(
        self,
        state: _RunState,
        conversation: Conversation | None,
        prompt: str,
        options: RunOptions,
        limit_s: float,
    ) -> None:
        """``_run_cli`` z przeniesieniem na kolejne konto Claude po limicie albo błędzie logowania.

        Konto, które odmówiło, dostaje przerwę (``konta.odsun``), a przebieg wznawia tę samą
        sesję CLI na następnym koncie. Gdy konta się skończą, zostaje błąd ostatniej próby.
        """
        profil = self._settings.claude_profile_dir
        koniec = time.monotonic() + limit_s
        prompt_po_zmianie: str | None = None
        while True:
            pozostalo = koniec - time.monotonic()
            if pozostalo <= 0:
                raise RunTimedOut
            blad: CliFailure | None = None
            try:
                await self._run_cli(state, conversation, prompt, options, pozostalo, prompt_po_zmianie)
                wynik = state.result or {}
                tekst = _tekst_bledu(wynik) if wynik.get("is_error") else ""
            except BladZlecenia:
                raise
            except CliFailure as error:
                blad, tekst = error, str(error)
            rodzaj = konta.rodzaj_bledu(tekst) if tekst else None
            if rodzaj is None or not state.konto_claude:
                if blad is not None:
                    raise blad
                return
            konta.odsun(profil, state.konto_claude, rodzaj)
            nastepne = konta.wybierz(profil, pomin=state.konta_wyprobowane)
            if nastepne is None or konta.przerwa_do(profil, nastepne.nazwa):
                logger.error(
                    "Przebieg %s: konto Claude %s — %s; brak innego dostępnego konta",
                    state.run_id,
                    state.konto_claude,
                    rodzaj,
                )
                if blad is not None:
                    raise blad
                return
            logger.warning(
                "Przebieg %s: konto Claude %s — %s; przechodzę na konto %s",
                state.run_id,
                state.konto_claude,
                rodzaj,
                nastepne.nazwa,
            )
            # Dopiski wpisane na wejście, których poprzedni proces nie odebrał, idą z poleceniem:
            # ich stan (przekazana) już się nie cofnie, więc nikt inny ich nie dostarczy.
            zalegle = [tekst for _, tekst in state.w_drodze]
            # Narzędzia, których proces nie skończył, kończą się z nim; nowa próba ma własne.
            await self._close_open_calls(state, "failed")
            _przed_kolejna_proba(state)
            async with self._db.session() as session:
                # Pierwsza próba mogła założyć sesję CLI — kolejna ma ją wznowić.
                conversation = await session.get(Conversation, state.conversation_id)
            prompt_po_zmianie = PROMPT_ZMIANY_KONTA + prompt
            if zalegle:
                prompt_po_zmianie += "\n\nDopiski użytkownika z czasu pracy:\n\n" + "\n\n".join(zalegle)

    async def _run_cli(
        self,
        state: _RunState,
        conversation: Conversation | None,
        prompt: str,
        options: RunOptions,
        limit_s: float,
        prompt_po_zmianie: str | None = None,
    ) -> None:
        settings = self._settings
        # Bez piaskownicy konto klienta nie pracuje (tak jak terminal modułu Kod) — odmowa
        # przed sesją CLI i katalogiem zadania, więc nic po niej nie zostaje. Sprawność bwrap
        # jest zapamiętana w procesie, więc wybór ścieżki niżej daje ten sam wynik.
        if state.owner_id != ADMIN_OWNER and not piaskownica_wlaczona(settings):
            raise BrakPiaskownicy()
        if piaskownica_wlaczona(settings):
            # Lista sekretów do zasłonięcia gotowa przed mostem MCP i katalogiem zadania: pierwsze
            # przeszukanie idzie w wątku, a przerwanie tutaj nie zostawia otwartych zasobów.
            await piaskownica.przygotuj_sekrety()
        session_id, resume, digest = await self._session_for(state, conversation)
        if resume and prompt_po_zmianie:
            prompt = prompt_po_zmianie
        konto = konta.wybierz(
            settings.claude_profile_dir,
            pomin=state.konta_wyprobowane,
            preferowane=_konto_rozmowy(conversation),
        )
        state.konto_claude = konto.nazwa if konto else ""
        if konto is not None:
            state.konta_wyprobowane.add(konto.nazwa)
            await self._przyklej_konto(state, konto.nazwa)
        run_dir = settings.work_dir / f"cli-{state.run_id}"
        run_dir.mkdir(parents=True, exist_ok=True)
        cwd = options.workspace or settings.agent_dir
        cwd.mkdir(parents=True, exist_ok=True)
        config_path = run_dir / "mcp.json"
        hooki = kopiuj_hooki(settings, run_dir)
        pliki = przygotuj_pliki(settings, options, run_dir, hooki)
        command = build_command(settings, config_path, session_id, resume, options=options, pliki=pliki)
        env = cli_environment(
            settings, run_dir, code=options.mode == "code", konto=konto, wlasciciel=state.owner_id
        )
        projekt_sesji = options.workspace if options.mode == "code" else None
        most: most_mcp.MostMcp | None = None
        lacze: posrednik_sieci.Lacze | None = None
        potok: int | None = None
        proces_env = env
        if piaskownica_wlaczona(settings):
            # Serwer MCP zostaje poza piaskownicą (potrzebuje kodu Nexusa i bazy), a CLI
            # dostaje do niego przelotkę przez gniazdo w katalogu zadania.
            most = most_mcp.MostMcp(
                run_dir,
                srodowisko_mcp(
                    state.run_id, state.conversation_id, state.owner_id, options.gosc, projekt=projekt_sesji
                ),
            )
            await most.start()
            config_path.write_text(
                json.dumps(most_mcp.konfiguracja_przez_most(most, node_bin(settings), MCP_SERVER_NAME)),
                encoding="utf-8",
            )
            if not siec_hosta(settings):
                # Bez sieci hosta: model i narzędzia sieciowe CLI (WebFetch, git i npm w trybie Kod)
                # idą przez pośrednika, a usługi na pętli zwrotnej serwera są poza zasięgiem.
                lacze = posrednik_sieci.Lacze()
            try:
                command, proces_env, potok = cli_w_piaskownicy(
                    settings,
                    command,
                    env,
                    cwd=cwd,
                    run_dir=run_dir,
                    katalog_gniazda=most.katalog_gniazda,
                    lacze=lacze,
                    dodatkowy_zapis=(options.git_projektu,) if options.git_projektu else (),
                    odczyt_dodatkowy=(hooki,),
                )
            except BaseException:
                if lacze is not None:
                    lacze.zamknij()
                raise
        else:
            config_path.write_text(
                json.dumps(
                    mcp_config(
                        state.run_id,
                        state.conversation_id,
                        state.owner_id,
                        options.gosc,
                        projekt=projekt_sesji,
                    )
                ),
                encoding="utf-8",
            )
        try:
            if lacze is not None:
                # Pośrednik słucha, zanim w piaskownicy ruszą przekaźnik i CLI. Start trwa
                # ułamek milisekundy i nie oddaje pętli, więc przerwanie nie zastanie go w połowie.
                lacze.otworz()
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=cwd,
                env=proces_env,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                limit=STREAM_LINE_LIMIT,
                start_new_session=True,
                pass_fds=(potok,) if potok is not None else (),
            )
        except BaseException:
            if lacze is not None:
                lacze.zamknij()
            raise
        finally:
            # Potok ma już CLI; po stronie serwera koniec do odczytu nie jest potrzebny.
            if potok is not None:
                os.close(potok)
        stderr_tail: deque[str] = deque(maxlen=STDERR_TAIL_LINES)
        cancel = asyncio.Event()
        watcher = asyncio.create_task(self._watch_cancel(state.run_id, cancel))
        stderr_task = asyncio.create_task(_collect(process.stderr, stderr_tail))
        reader = asyncio.create_task(self._consume(process, state))
        cancel_wait = asyncio.create_task(cancel.wait())
        shutdown_wait = asyncio.create_task(self._shutdown.wait())
        zatrzymanie = asyncio.Event()
        straznik = asyncio.create_task(self._straznik(state, zatrzymanie))
        zatrzymanie_wait = asyncio.create_task(zatrzymanie.wait())
        dostawca: asyncio.Task[None] | None = None
        try:
            assert process.stdin is not None
            # Wejście zostaje otwarte: zamyka je dopiero wynik tury, po którym nic nie
            # trwa w tle i nic nie czeka (``_po_wyniku``) — inaczej dopisek nie miałby którędy
            # dojść, a CLI nie zacząłby tury po zakończeniu pracy w tle.
            state.wejscie = process.stdin
            await self._pisz(state, digest + prompt)
            dostawca = asyncio.create_task(self._dostarczaj_dopiski(state))
            done, _ = await asyncio.wait(
                {reader, cancel_wait, shutdown_wait, zatrzymanie_wait},
                timeout=limit_s,
                return_when=asyncio.FIRST_COMPLETED,
            )
            if reader not in done:
                # Najpierw przerwanie tury (zapisana w sesji, wznawialna), dopiero potem sygnały.
                await self._przerwij(process, state, reader)
                reader.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await reader
                if cancel_wait in done:
                    raise RunCancelled
                if zatrzymanie_wait in done:
                    raise RunZatrzymany(state.powod_konca)
                raise RunInterrupted if shutdown_wait in done else RunTimedOut
            reader.result()
            returncode = await process.wait()
            await stderr_task
            await self._flush_all(state)
            if state.result is None:
                raise CliFailure(f"kod wyjścia {returncode}\n" + "\n".join(stderr_tail))
            if state.result.get("is_error"):
                state.result.setdefault("stderr", "\n".join(stderr_tail))
        finally:
            watcher.cancel()
            cancel_wait.cancel()
            shutdown_wait.cancel()
            straznik.cancel()
            zatrzymanie_wait.cancel()
            state.wejscie_zamkniete = True
            if dostawca is not None:
                dostawca.cancel()
                await asyncio.gather(dostawca, return_exceptions=True)
            if process.returncode is None:
                await _terminate(process)
            if not stderr_task.done():
                stderr_task.cancel()
            # `cancel()` samo niczego nie kończy — zaznacza tylko prośbę. Bez zebrania
            # zadań wychodzimy z biegu, zanim `_watch_cancel` domknie swoją sesję bazy,
            # i zostawiamy zadanie w trakcie wycofywania transakcji. W usłudze pętla
            # działa dalej i zdąży je posprzątać; w testach pętla zamyka się zaraz po
            # biegu i `asyncio.runners._cancel_all_tasks` potrafił na takim zadaniu
            # stanąć na zawsze — cała bramka wydania wisiała wtedy do limitu czasu.
            await asyncio.gather(
                watcher,
                cancel_wait,
                shutdown_wait,
                straznik,
                zatrzymanie_wait,
                stderr_task,
                return_exceptions=True,
            )
            if most is not None:
                await most.zamknij()
            if lacze is not None:
                lacze.zamknij()
            _remove_tree(run_dir)
            _remove_tree(hooki)

    async def _przerwij(
        self, process: asyncio.subprocess.Process, state: _RunState, reader: asyncio.Task[None]
    ) -> None:
        """Kończy pracę CLI tak, żeby przerwana tura została w zapisie sesji.

        SIGTERM zostawia turę bez wyniku i bez zapisu tego, co agent zrobił od ostatniej wiadomości.
        Żądanie sterujące ``interrupt`` na wejściu ``stream-json`` kończy turę wynikiem
        ``error_during_execution`` (zapisana, wznawialna), a zamknięte potem wejście kończy proces.
        Gdy CLI nie odpowie w ``PRZERWANIE_S`` — SIGTERM, a po nim SIGKILL (``_terminate``).
        """
        if process.returncode is None and state.wejscie is not None and not state.wejscie_zamkniete:
            wyniki = len(state.results)
            state.przerwanie = True
            zadanie = {
                "type": "control_request",
                "request_id": f"przerwij-{uuid.uuid4().hex[:12]}",
                "request": {"subtype": "interrupt"},
            }
            try:
                state.wejscie.write((json.dumps(zadanie) + "\n").encode("utf-8"))
                await state.wejscie.drain()
                termin = time.monotonic() + PRZERWANIE_S
                while time.monotonic() < termin and len(state.results) == wyniki and not reader.done():
                    await asyncio.sleep(0.05)
                logger.info(
                    "Przebieg %s: tura przerwana żądaniem interrupt (%s)",
                    state.run_id,
                    "wynik zapisany" if len(state.results) > wyniki else "bez wyniku w czasie",
                )
            except (BrokenPipeError, ConnectionResetError):
                pass
            await self._zamknij_wejscie(state)
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(process.wait(), PRZERWANIE_S)
        await _terminate(process)

    async def _watch_cancel(self, run_id: uuid.UUID, cancel: asyncio.Event) -> None:
        while not cancel.is_set():
            await asyncio.sleep(CANCEL_POLL_SECONDS)
            async with self._db.session() as session:
                wiersz = (
                    await session.execute(select(Run.id, Run.cancel_requested).where(Run.id == run_id))
                ).first()
                await session.execute(update(Run).where(Run.id == run_id).values(heartbeat_at=utcnow()))
            # Brak wiersza: przebieg zniknął z rozmową albo kontem. Wyniku nie ma komu oddać,
            # więc CLI kończy pracę, a z nim piaskownica ze wszystkim, co zostawił w tle.
            if wiersz is None or wiersz.cancel_requested:
                cancel.set()

    async def _straznik(self, state: _RunState, zatrzymanie: asyncio.Event) -> None:
        """Zatrzymuje przebieg, gdy konto nie ma już kredytów, zadanie przekroczyło pułap
        planu albo agent od dawna nic nie robi.

        Klient płaci za pracę, więc przebieg trwa, dopóki starcza kredytów. Saldo schodzi
        dopiero po przebiegu, dlatego od salda odejmowany jest koszt wszystkich trwających
        przebiegów tego samego konta rozliczeniowego (``_w_toku``). Pułap (``platnosci.pulapy``)
        dotyczy jednego zadania i nie zależy od salda: duże saldo nie znika w jednym przebiegu.
        """
        state.konto = await konto_rozliczeniowe(self._db, state.owner_id)
        state.pulap = await pulapy.pulap_przebiegu(self._settings, self._db, state.owner_id)
        w_toku = self._w_toku.setdefault(state.konto, {})
        while True:
            await asyncio.sleep(self._settings.run_check_s)
            if time.monotonic() - state.ostatnie_zdarzenie > self._settings.run_idle_s:
                state.powod_konca = "bezczynnosc"
                zatrzymanie.set()
                return
            w_toku[state.run_id] = await self._koszt_do_tej_pory(state)
            if state.pulap and w_toku[state.run_id] > state.pulap:
                state.powod_konca = "pulap"
                zatrzymanie.set()
                return
            saldo = (await kredyty.stan(self._db, state.konto)).saldo
            # Koszt równy saldu jeszcze się w nim mieści; zatrzymuje dopiero jego przekroczenie.
            if saldo - sum(w_toku.values()) < 0:
                state.powod_konca = "kredyty"
                zatrzymanie.set()
                return

    async def _koszt_do_tej_pory(self, state: _RunState) -> int:
        """Koszt przebiegu liczony tak samo jak przy rozliczeniu, z bieżącą turą włącznie."""
        async with self._db.session() as session:
            narzedzia = list(
                (await session.scalars(select(ToolCall.name).where(ToolCall.run_id == state.run_id))).all()
            )
        return kredyty.koszt_przebiegu(_zuzycie_przebiegu(state), narzedzia)

    def _zwolnij_koszt(self, state: _RunState) -> None:
        """Usuwa przebieg z kosztów trwających: jego koszt jest już w saldzie albo przepadł."""
        if state.konto is not None:
            self._w_toku.get(state.konto, {}).pop(state.run_id, None)

    # --- wejście CLI i dopiski z czasu pracy (nexus.dopiski) -------------------------------

    async def _pisz(self, state: _RunState, tekst: str) -> bool:
        """Jedna wiadomość użytkownika na wejście CLI; ``False``, gdy wejścia już nie ma."""
        if state.wejscie is None or state.wejscie_zamkniete:
            return False
        linia = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": tekst}]}}
        try:
            state.wejscie.write((json.dumps(linia, ensure_ascii=False) + "\n").encode("utf-8"))
            await state.wejscie.drain()
        except (BrokenPipeError, ConnectionResetError):
            state.wejscie_zamkniete = True
            return False
        return True

    async def _zamknij_wejscie(self, state: _RunState) -> None:
        if state.wejscie is None or state.wejscie_zamkniete:
            return
        state.wejscie_zamkniete = True
        with contextlib.suppress(Exception):
            state.wejscie.close()

    async def _oczekujace_dopiski(self, run_id: uuid.UUID) -> list[Message]:
        async with self._db.session() as session:
            wiadomosci = (
                await session.scalars(
                    select(Message)
                    .where(Message.run_id == run_id, Message.kind == "user")
                    .order_by(Message.id)
                )
            ).all()
        return [wiadomosc for wiadomosc in wiadomosci if dopiski.stan(wiadomosc) == dopiski.OCZEKUJE]

    async def _ustaw_stan_dopisku(self, message_id: int, stan: str) -> None:
        async with self._db.session() as session:
            wiadomosc = await session.get(Message, message_id)
            if wiadomosc is not None and dopiski.stan(wiadomosc) is not None:
                if dopiski.naprzod(dopiski.stan(wiadomosc), stan):
                    wiadomosc.meta = dopiski.z_stanem(wiadomosc.meta, stan)

    async def _przekaz(self, state: _RunState, wiadomosci: list[Message]) -> None:
        """Wpisuje dopiski na wejście CLI; agent dostanie je po bieżącym kroku."""
        for wiadomosc in wiadomosci:
            decyzja = polecenia.rozpoznaj(_tekst_wiadomosci(wiadomosc), state.tryb)
            if decyzja.do_cli is None:
                # Polecenie, na które odpowiada Nexus: agent nic nie dostaje, dopisek jest obsłużony.
                await self._ustaw_stan_dopisku(wiadomosc.id, dopiski.PRZEKAZANA)
                await self._ustaw_stan_dopisku(wiadomosc.id, dopiski.ODEBRANA)
                await self.emit(state.run_id, "dopisek.odebrany", {"id": wiadomosc.id})
                await self._odpowiedz_na_polecenie(state, decyzja)
                continue
            tekst = _z_glosem(wiadomosc, decyzja.do_cli)
            # Stan przed zapisem na wejście: echo CLI może przyjść, zanim ten zapis by się skończył.
            await self._ustaw_stan_dopisku(wiadomosc.id, dopiski.PRZEKAZANA)
            state.w_drodze.append((wiadomosc.id, tekst))
            if not await self._pisz(state, tekst):
                state.w_drodze = deque(wpis for wpis in state.w_drodze if wpis[0] != wiadomosc.id)
                return

    async def _echo(self, state: _RunState, message: dict[str, Any]) -> None:
        """Echo wiadomości z wejścia: pierwsza to treść zadania, kolejne to odebrane dopiski.

        CLI oddaje echo każdej wiadomości osobno i w kolejności zapisu (sprawdzone dla dwóch
        dopisków w jednym kroku), więc wystarczy kolejka; treść rozstrzyga, gdyby kiedyś
        przestało to być prawdą.
        """
        state.po_wyniku = False
        if not state.prompt_potwierdzony:
            state.prompt_potwierdzony = True
            return
        if not state.w_drodze:
            return
        content = message.get("content")
        tekst = (
            "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
            if isinstance(content, list)
            else str(content or "")
        )
        message_id = next((id_ for id_, wpisany in state.w_drodze if wpisany == tekst), state.w_drodze[0][0])
        state.w_drodze = deque(wpis for wpis in state.w_drodze if wpis[0] != message_id)
        await self._ustaw_stan_dopisku(message_id, dopiski.ODEBRANA)
        await self.emit(state.run_id, "dopisek.odebrany", {"id": message_id})

    async def _po_wyniku(self, state: _RunState) -> None:
        """Koniec tury: wejście zostaje otwarte tylko wtedy, gdy praca jeszcze nie jest skończona.

        Zostaje, gdy w tle trwają zadania (CLI zacznie po nich nową turę), gdy agent nie
        odebrał jeszcze wpisanego dopisku albo gdy dopisek czeka w bazie — ten idzie od razu
        na wejście i otwiera kolejną turę. W pozostałych przypadkach zamknięte wejście kończy
        proces CLI.
        """
        if state.wejscie is None or state.wejscie_zamkniete or state.tlo or state.w_drodze:
            return
        if state.przerwanie:
            # Wynik przerwanej tury: dopisków już nie dostarczamy, wejście zamyka ``_przerwij``.
            return
        async with state.zamek_wejscia:
            oczekujace = await self._oczekujace_dopiski(state.run_id)
            if oczekujace:
                await self._przekaz(state, oczekujace)
                return
            await self._zamknij_wejscie(state)

    async def _dostarczaj_dopiski(self, state: _RunState) -> None:
        """Pętla przebiegu: dopiski z bazy na wejście CLI i awaryjne zamknięcie wejścia."""
        while not state.wejscie_zamkniete:
            await asyncio.sleep(DOPISKI_CO_S)
            try:
                async with state.zamek_wejscia:
                    if state.wejscie_zamkniete:
                        return
                    oczekujace = await self._oczekujace_dopiski(state.run_id)
                    if oczekujace:
                        await self._przekaz(state, oczekujace)
                        continue
                    if (
                        state.po_wyniku
                        and not state.tlo
                        and time.monotonic() - state.ostatnie_zdarzenie > CISZA_PO_WYNIKU_S
                    ):
                        # Tura skończona, w tle nic nie trwa, a CLI od minuty milczy: sam już
                        # nie ruszy. Nieodebrane dopiski przejmie następne zadanie rozmowy.
                        logger.warning(
                            "Przebieg %s: CLI milczy po wyniku, zamykam wejście (dopisków w drodze: %d)",
                            state.run_id,
                            len(state.w_drodze),
                        )
                        await self._zamknij_wejscie(state)
                        return
            except Exception:  # noqa: BLE001 - pętla pomocnicza nie może zabić przebiegu
                logger.exception("Błąd doręczania dopisków w przebiegu %s", state.run_id)

    # --- strumień CLI ----------------------------------------------------------------------

    async def _consume(self, process: asyncio.subprocess.Process, state: _RunState) -> None:
        assert process.stdout is not None
        while True:
            line = await process.stdout.readline()
            if not line:
                return
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                logger.debug("Pominięto wiersz spoza JSON: %s", line[:200])
                continue
            if isinstance(event, dict):
                await self.handle_event(state, event)

    async def handle_event(self, state: _RunState, event: dict[str, Any]) -> None:
        """Tłumaczy jedno zdarzenie strumienia CLI (także zdarzenia podagentów)."""
        kind = event.get("type")
        parent = event.get("parent_tool_use_id") or None
        state.ostatnie_zdarzenie = time.monotonic()
        if kind == "user" and event.get("isReplay"):
            # Echo wiadomości z wejścia (``--replay-user-messages``), nie wynik narzędzia.
            await self._echo(state, event.get("message") or {})
            return
        if kind in ("assistant", "stream_event"):
            state.po_wyniku = False
        if kind == "system":
            await self._system(state, event)
        elif kind == "stream_event":
            # Fragmenty odpowiedzi strumieniuje tylko agent główny; podagenci przysyłają całe bloki.
            if parent is None:
                await self._stream_event(state, event.get("event") or {})
        elif kind == "assistant":
            if parent is None:
                _zapamietaj_zuzycie(state, event.get("message") or {})
            await self._assistant(state, event.get("message") or {}, parent)
        elif kind == "user":
            await self._tool_results(state, event.get("message") or {}, parent)
        elif kind == "result" and parent is None:
            state.results.append(event)
            state.zuzycie_tury.clear()
            state.result = event
            if state.przerwanie:
                # Wynik tury przerwanej przez Nexusa (``_przerwij``): to nie jest koniec pracy agenta.
                return
            state.po_wyniku = True
            await self._po_wyniku(state)
        elif kind == "rate_limit_event":
            await self._rate_limit(state, event.get("rate_limit_info") or {})

    async def _system(self, state: _RunState, event: dict[str, Any]) -> None:
        subtype = event.get("subtype")
        if subtype == "background_tasks_changed":
            state.tlo = bool(event.get("tasks"))
            return
        if subtype == "init":
            # Po zakończeniu podagentów w tle CLI rozpoczyna kolejną turę z nowym „init”.
            state.po_wyniku = False
            state.session_id = event.get("session_id", "") or state.session_id
            state.model = event.get("model", "") or state.model
            if state.init_seen:
                return
            state.init_seen = True
            failed = [
                server.get("name")
                for server in event.get("mcp_servers") or []
                if isinstance(server, dict) and server.get("status") not in ("connected", None)
            ]
            if failed:
                await self.emit(
                    state.run_id, "notice", {"text": "Narzędzia serwera są niedostępne (błąd serwera MCP)."}
                )
        elif subtype == "task_notification":
            tool_use_id = str(event.get("tool_use_id") or "")
            call = state.calls.get(tool_use_id)
            if call is None or not call.agent:
                return
            status = AGENT_STATUS.get(str(event.get("status") or "").lower(), "done")
            summary = agent_output(str(event.get("summary") or ""))
            await self._finish_call(state, tool_use_id, status, summary or _status_text(status), [])
        elif subtype == "task_progress":
            tool_use_id = str(event.get("tool_use_id") or "")
            call = state.calls.get(tool_use_id)
            if call is None or not call.agent:
                return
            text = str(event.get("description") or event.get("last_tool_name") or "")
            if text:
                await self.emit(
                    state.run_id, "tool.progress", {"tool_use_id": tool_use_id, "text": text[:300]}
                )

    async def _stream_event(self, state: _RunState, event: dict[str, Any]) -> None:
        kind = event.get("type")
        if kind == "content_block_delta":
            delta = event.get("delta") or {}
            if delta.get("type") == "text_delta":
                state.text.parts.append(delta.get("text", ""))
                await self._flush(state.run_id, state.text)
            elif delta.get("type") == "thinking_delta":
                state.thinking.parts.append(delta.get("thinking", ""))
                await self._flush(state.run_id, state.thinking)
        elif kind == "content_block_start":
            await self._flush_all(state)
            block = event.get("content_block") or {}
            name = block.get("name", "")
            if block.get("type") == "tool_use" and name not in HIDDEN_TOOLS:
                await self.emit(state.run_id, "tool.pending", {"name": tool_display_name(name)})
            elif block.get("type") == "text":
                await self.emit(state.run_id, "text.block", {})
        elif kind == "message_stop":
            await self._flush_all(state)

    async def _assistant(self, state: _RunState, message: dict[str, Any], parent: str | None) -> None:
        if parent is None:
            await self._flush_all(state)
        content = []
        for block in message.get("content") or []:
            if not isinstance(block, dict):
                continue
            kind = block.get("type")
            if kind == "tool_use":
                name = block.get("name", "")
                if name in HIDDEN_TOOLS:
                    continue
                await self._start_call(state, block, parent)
                block = {**block, "name": tool_display_name(name)}
            elif kind == "text" and parent is not None:
                if block.get("text"):
                    data = {"parent_tool_use_id": parent}
                    await self.emit(state.run_id, "text.block", data)
                    await self.emit(state.run_id, "text.delta", {**data, "text": block["text"]})
                continue
            if kind in ("text", "thinking", "tool_use"):
                content.append(block)
        if parent is not None:
            return
        if message.get("model") == "<synthetic>" and konta.rodzaj_bledu(_tekst_tresci(content)):
            # Komunikat CLI o limicie albo logowaniu konta silnika: sprawa operatora, nie rozmowy.
            # Przebieg przechodzi na inne konto albo kończy się błędem z ``friendly_error``.
            return
        if message.get("model") == "<synthetic>" and state.potwierdzenie:
            # Wynik lokalnego polecenia CLI (np. /compact) po angielsku — klient dostaje komunikat Nexusa.
            content = [{"type": "text", "text": state.potwierdzenie}]
            await self.emit(state.run_id, "text.block", {})
            await self.emit(state.run_id, "text.delta", {"text": state.potwierdzenie})
            state.potwierdzenie = ""
        if message.get("model"):
            state.model = message["model"]
        if content:
            await self._append(state, "assistant", "assistant", content, {"model": message.get("model", "")})

    async def _start_call(self, state: _RunState, block: dict[str, Any], parent: str | None) -> None:
        tool_use_id = block.get("id", "")
        raw_name = block.get("name", "")
        name = tool_display_name(raw_name)
        raw_input = block.get("input") if isinstance(block.get("input"), dict) else {}
        agent = raw_name in AGENT_TOOLS
        async with self._db.session() as session:
            call = ToolCall(run_id=state.run_id, tool_use_id=tool_use_id, name=name, input=raw_input)
            session.add(call)
            await session.flush()
            state.calls[tool_use_id] = _Call(
                call.id,
                name,
                time.monotonic(),
                parent=parent,
                mcp=raw_name.startswith(MCP_PREFIX),
                agent=agent,
            )
        data: dict[str, Any] = {"tool_use_id": tool_use_id, "name": name, "input": input_preview(raw_input)}
        if parent is not None:
            data["parent_tool_use_id"] = parent
        if agent:
            data["agent"] = {
                "description": str(raw_input.get("description") or "")[:200],
                "subagent_type": str(raw_input.get("subagent_type") or ""),
                "background": bool(raw_input.get("run_in_background")),
            }
        await self.emit(state.run_id, "tool.started", data)

    async def _tool_results(self, state: _RunState, message: dict[str, Any], parent: str | None) -> None:
        content = message.get("content")
        if not isinstance(content, list):
            return
        stored = []
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "tool_result":
                continue
            tool_use_id = block.get("tool_use_id", "")
            call = state.calls.get(tool_use_id)
            if call is None:
                continue
            status = "error" if block.get("is_error") else "done"
            files: list[dict[str, Any]] = []
            dane: dict[str, str] | None = None
            if call.agent:
                text = result_text(block)
                if not block.get("is_error") and BACKGROUND_AGENT_MARKER in text.lower():
                    # Podagent w tle: wynik przyjdzie w zdarzeniu task_notification.
                    call.background = True
                    await self.emit(
                        state.run_id, "tool.progress", {"tool_use_id": tool_use_id, "text": "Pracuje w tle…"}
                    )
                    stored.append({**block, "content": truncate_content(block.get("content"))})
                    continue
                summary = agent_output(text) or _status_text(status)
            elif call.mcp:
                summary, files = parse_tool_result(block)
                dane = None if block.get("is_error") else dane_odmowy(block)
            else:
                summary = builtin_summary(call.name, block)
            await self._finish_call(state, tool_use_id, status, summary, files, dane)
            if call.mcp:
                stored.append({**block, "content": strip_images(block.get("content"))})
            else:
                stored.append({**block, "content": truncate_content(block.get("content"))})
        if stored and parent is None:
            await self._append(state, "user", "tool_results", stored, {})

    async def _finish_call(
        self,
        state: _RunState,
        tool_use_id: str,
        status: str,
        summary: str,
        files: list[dict[str, Any]],
        dane: dict[str, str] | None = None,
    ) -> None:
        call = state.calls.pop(tool_use_id)
        duration = int((time.monotonic() - call.started) * 1000)
        if call.agent:
            # Podagent oddaje pliki wszystkich swoich wywołań (widoczne też w historii rozmowy).
            files = [*files, *call.files]
        async with self._db.session() as session:
            await session.execute(
                update(ToolCall)
                .where(ToolCall.id == call.call_id)
                .values(
                    status=status,
                    summary=summary[:2000],
                    duration_ms=duration,
                    output_file_ids=[f["id"] for f in files],
                )
            )
        if files:
            ancestor = state.calls.get(call.parent) if call.parent else None
            if ancestor is not None and ancestor.agent:
                ancestor.files.extend(files)
        data: dict[str, Any] = {
            "tool_use_id": tool_use_id,
            "name": call.name,
            "status": status,
            "summary": summary[:500],
            "files": files,
            "duration_ms": duration,
        }
        if dane:
            data["data"] = dane
        if call.parent is not None:
            data["parent_tool_use_id"] = call.parent
        await self.emit(state.run_id, "tool.finished", data)

    async def _close_open_calls(self, state: _RunState, status: str) -> None:
        """Wywołania bez wyniku (przerwany przebieg) oznacza jako anulowane lub błędne."""
        final = "cancelled" if status == "cancelled" else "error"
        summary = "Anulowano" if final == "cancelled" else "Przerwano"
        # Najpierw najgłębiej zagnieżdżone (odwrotna kolejność), żeby pliki trafiły do podagentów.
        for tool_use_id in reversed(list(state.calls)):
            if tool_use_id in state.calls:
                await self._finish_call(state, tool_use_id, final, summary, [])

    async def _rate_limit(self, state: _RunState, info: dict[str, Any]) -> None:
        """Zapamiętuje stan limitów konta (moduł Agenci) i ostrzega przy ich wyczerpywaniu."""
        if not isinstance(info, dict) or not info:
            return
        payload = json.dumps({**info, "updated_at": utcnow().isoformat()}, ensure_ascii=False)
        try:
            async with self._db.session() as session:
                await session.merge(Setting(key=RATE_LIMIT_KEY, value=payload, updated_at=utcnow()))
        except Exception:  # noqa: BLE001 - informacja pomocnicza, równoległe zapisy mogą się zderzyć
            logger.debug("Nie zapisano stanu limitów konta", exc_info=True)
        # Stan limitów kont silnika zostaje po stronie operatora: w ustawieniach i w dzienniku.
        # Użytkownik nie może się z aplikacji dowiedzieć, z jakiego konta korzysta ani ile
        # zostało jego limitu — widzi wyłącznie własne saldo kredytów.
        if state.konto_claude and not str(info.get("status") or "allowed").startswith("allowed"):
            # Konto odmówiło: odpoczywa do odnowienia limitu, a kolejne przebiegi biorą inne.
            konta.odsun(
                self._settings.claude_profile_dir, state.konto_claude, konta.LIMIT, _odnowienie(info)
            )
        warning = rate_limit_warning(info)
        if warning and not state.limit_warned:
            state.limit_warned = True
            logger.warning("Limity konta silnika (przebieg %s): %s", state.run_id, warning)


#: Klucz ``Conversation.meta`` z kontem Claude, na którym pracuje rozmowa (przyklejanie przy rotacji).
KLUCZ_KONTA_ROZMOWY = "konto_claude"


def _konto_rozmowy(conversation: Conversation | None) -> str | None:
    nazwa = (conversation.meta or {}).get(KLUCZ_KONTA_ROZMOWY) if conversation is not None else None
    return nazwa if isinstance(nazwa, str) and nazwa else None


def _status_text(status: str) -> str:
    return {"done": "Zakończono", "cancelled": "Anulowano"}.get(status, "Nie powiodło się")


def _tekst_wiadomosci(message: Message) -> str:
    """Tekst wiadomości użytkownika (bloki tekstowe), bez dopisków runnera."""
    return "\n".join(
        block.get("text", "")
        for block in message.content
        if isinstance(block, dict) and block.get("type") == "text"
    ).strip()


def _z_glosem(message: Message, text: str) -> str:
    """Treść dla CLI z uwagą o rozmowie głosowej, gdy wiadomość przyszła głosem."""
    if (message.meta or {}).get("voice"):
        return f"{VOICE_INSTRUCTION}\n\n{text}"
    return text


def _prompt_text(message: Message | None) -> str:
    if message is None:
        raise CliFailure("brak wiadomości użytkownika dla zadania")
    return _z_glosem(message, _tekst_wiadomosci(message))


def _usage(result: dict[str, Any]) -> dict[str, Any]:
    usage = result.get("usage") or {}
    summary: dict[str, Any] = {
        name: int(usage.get(name) or 0)
        for name in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        )
    }
    for name in ("num_turns", "duration_ms", "total_cost_usd"):
        if name in result:
            summary[name] = result[name]
    return summary


def _usage_total(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Zużycie wszystkich tur przebiegu (podagenci w tle wydłużają przebieg o kolejne tury)."""
    total: dict[str, Any] = {}
    for result in results:
        for name, value in _usage(result).items():
            if name == "total_cost_usd":
                # CLI podaje koszt narastająco w obrębie procesu.
                total[name] = value
            elif isinstance(value, int | float):
                total[name] = total.get(name, 0) + value
    return total


def _sekundy_od(chwila: datetime | None) -> float:
    """Ile sekund minęło od chwili zapisanej w bazie (0, gdy jej nie ma)."""
    return 0.0 if chwila is None else (utcnow() - chwila).total_seconds()


def _czas_slownie(sekundy: int) -> str:
    """„6 h” albo „90 min” — do komunikatów dla użytkownika."""
    if sekundy >= 3600 and sekundy % 3600 == 0:
        return f"{sekundy // 3600} h"
    return f"{max(1, sekundy // 60)} min"


def _zapamietaj_zuzycie(state: _RunState, message: dict[str, Any]) -> None:
    """Zużycie jednego wywołania modelu; tę samą odpowiedź CLI potrafi przysłać kilka razy."""
    usage = message.get("usage")
    if isinstance(usage, dict) and message.get("id"):
        state.zuzycie_tury[str(message["id"])] = usage
        # Wejście ostatniego wywołania (z cache) to wielkość kontekstu agenta w tej chwili.
        kontekst = sum(
            int(usage.get(klucz) or 0)
            for klucz in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        )
        if kontekst:
            state.kontekst = kontekst


def _zuzycie_przebiegu(state: _RunState) -> dict[str, Any]:
    """Zużycie przebiegu razem z bieżącą, niedokończoną turą (przerwanie, zatrzymanie)."""
    tury = list(state.results)
    if state.zuzycie_tury:
        tura: dict[str, Any] = {}
        for usage in state.zuzycie_tury.values():
            for name, value in usage.items():
                if isinstance(value, int | float):
                    tura[name] = tura.get(name, 0) + value
        tury.append({"usage": tura})
    wynik = _usage_total(tury)
    if state.kontekst:
        wynik["kontekst_tokenow"] = state.kontekst
    return wynik


def _tekst_bledu(result: dict[str, Any]) -> str:
    """Treść błędu z wyniku CLI: odpowiedź, lista błędów i koniec wyjścia błędów."""
    return " ".join(
        str(part)
        for part in (result.get("result"), " ".join(result.get("errors") or []), result.get("stderr"))
        if part
    )


def _result_error(result: dict[str, Any]) -> str:
    subtype = result.get("subtype", "")
    if subtype == "error_max_turns":
        return "Osiągnięto limit kroków agenta dla jednego zadania."
    return friendly_error(_tekst_bledu(result) or subtype)


def _tekst_tresci(content: list[dict[str, Any]]) -> str:
    return " ".join(str(block.get("text") or "") for block in content if block.get("type") == "text")


def _odnowienie(info: dict[str, Any]) -> float | None:
    """Najpóźniejsza chwila odnowienia limitu z ``rate_limit_event`` (sekundy epoki) albo ``None``."""
    chwile = [info.get("resetsAt")]
    okna = info.get("unifiedWindows")
    if isinstance(okna, dict):
        chwile += [okno.get("resetsAt") for okno in okna.values() if isinstance(okno, dict)]
    liczby = [float(c) for c in chwile if isinstance(c, int | float) and not isinstance(c, bool)]
    return max(liczby) if liczby else None


def _przed_kolejna_proba(state: _RunState) -> None:
    """Stan przebiegu gotowy na kolejny proces CLI (zużycie i wywołania zostają)."""
    state.result = None
    state.wejscie = None
    state.wejscie_zamkniete = False
    state.prompt_potwierdzony = False
    state.w_drodze.clear()
    state.tlo = False
    state.po_wyniku = False
    state.ostatnie_zdarzenie = time.monotonic()
    # Nowy proces przysyła własne „init” (stan serwera MCP trzeba zgłosić od nowa).
    state.init_seen = False


async def _collect(stream: asyncio.StreamReader | None, tail: deque[str]) -> None:
    if stream is None:
        return
    while True:
        line = await stream.readline()
        if not line:
            return
        tail.append(line.decode("utf-8", "replace").rstrip())


async def _terminate(process: asyncio.subprocess.Process) -> None:
    """Kończy CLI wraz z procesami potomnymi (serwer MCP, podagenci, programy narzędzi)."""
    if process.returncode is not None:
        return
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGTERM)
    try:
        await asyncio.wait_for(process.wait(), TERMINATE_GRACE_SECONDS)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(process.pid, signal.SIGKILL)
        await process.wait()


def _remove_tree(path: Path) -> None:
    # Także katalogi robocze warstw overlay (prawa 000) — inaczej katalog zadania zostałby.
    piaskownica.usun_drzewo(path)
