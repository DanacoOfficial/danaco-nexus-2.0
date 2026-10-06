"""Programy serwera a agent: katalog ``/danaco/programy`` i droga do każdego programu.

Na serwerze stoi ponad tysiąc programów. Agent, który widzi tylko programy z własnym narzędziem
w ``nexus.tools``, nie wie o reszcie — odpowiada wtedy, że czegoś nie umie (np. tworzyć muzyki),
choć program do tego stoi na serwerze. Dlatego Nexus ma do użycia wszystkie programy serwera,
a agent nie dostaje gotowców robiących pracę za model: sam z nich korzysta przez ``run_program``.

Wiedza o programach przychodzi warstwami, jak w sesjach serwera (serwer MCP ``danaco-programy``):

1. na starcie — drzewo dziedzin katalogu z opisem zawartości każdej (``dziedziny_dla_instrukcji``),
   w instrukcji serwera narzędzi, a nie w instrukcji systemowej; wykazu programów na starcie nie ma;
2. na żądanie — wszystkie programy otwartej dziedziny z krótkim opisem (``programy_dziedziny``,
   narzędzie ``server_programs``);
3. przed pierwszym użyciem w zadaniu — opis szczegółowy i instrukcja programu (skill z
   ``katalog/skille``, narzędzie ``program_instrukcja``); ``run_program`` odrzuca program,
   którego opisu agent w tym zadaniu nie pobrał.

Wszystko powstaje z katalogu serwera (``katalog/rejestr/*.json``, ``katalog/dzialy.json``) przy
każdym zadaniu, więc program dopisany do katalogu agent widzi od razu — bez zmian w kodzie Nexusa.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from nexus_agent.programs import paths as program_paths

REGISTRY = Path(os.environ.get("NEXUS_REJESTR_PROGRAMOW", "/danaco/programy/katalog/rejestr"))
#: Instrukcje programów (skille): ``<id>/SKILL.md`` z ``references/`` i ``scripts/`` oraz mapa
#: polecenie → id w ``indeks.json`` (``deploy/serwer/indeks-skilli.py``). Na starym serwerze
#: katalogu nie ma — indeks instrukcji nie ma wtedy znaczników, a narzędzie mówi to wprost.
SKILLS = Path(os.environ.get("NEXUS_SKILLE_PROGRAMOW", "/danaco/programy/katalog/skille"))
SKILL_INDEX = "indeks.json"
#: Katalog programów serwera — rozpoznawanie dziedziny programu po jego ścieżce.
PROGRAMS = program_paths.PROGRAMS

#: Programy, których agent nie widzi w spisie i nie uruchamia: silnik samego agenta
#: (jego nazwa nie wychodzi do użytkownika), obsługa kosza serwera i serwer poczty Stalwart
#: z jego narzędziem administracyjnym — to obsługa serwera, nie narzędzie do pracy użytkownika.
HIDDEN = frozenset({"claude", "danaco-kosz-fuse", "kosz-fuse (zrodlo)", "stalwart", "stalwart-cli"})

#: Programy, których nazwa zawiera nazwę innego silnika modeli, pod nazwą zastępczą: zasada
#: tożsamości nie dopuszcza takich nazw do tego, co czyta agent, a bez nazwy w wykazie model o programie
#: nie wiedział. Nazwa zastępcza z opisem bez nazw silników zastępuje prawdziwą w wykazie dziedziny
#: i u ``program_instrukcja``, a ``run_program`` wystawia ją w piaskownicy jako dowiązanie.
#: Katalog serwera nie ma dziś takich programów, więc wykaz jest pusty. Program o takiej nazwie
#: bez wpisu tutaj nie trafia do wykazu dziedziny (``_SILNIK``).
PLACEHOLDER: dict[str, tuple[str, str]] = {}

#: Usługi, na których działa sam Nexus: nie są narzędziami agenta, więc wpis katalogu
#: z programem w tym katalogu — wprost albo przez dowiązanie — pomijamy bez względu na nazwę.
SERVICES = program_paths.SERVICES

#: Programy, których ``run_program`` nie uruchamia, z powodem dla modelu. Usługi (postgres,
#: qdrant, valkey) są dozwolone — skrypt uruchamia je w tle i używa w tym samym wywołaniu;
#: tu zostaje obsługa samego serwera i programy wyłącznie okienkowe bez trybu wsadowego.
NOT_RUNNABLE: dict[str, str] = {
    **dict.fromkeys(
        ("docker", "systemctl", "mount", "logrotate"),
        "obsługa samego serwera — w piaskownicy nie ma czego obsłużyć",
    ),
    **dict.fromkeys(
        ("htop", "audacity", "kdenlive", "shotcut"),
        "program wyłącznie interaktywny — użyj wsadowego z tej samej dziedziny "
        "(top -b, melt dla projektów Kdenlive i Shotcut, sox i środowisko srodowiska/dzwiek dla dźwięku)",
    ),
    "ssh": "program sieciowy — piaskownica nie ma sieci",
    "linkicc": (
        "budowa device linku kończy się błędem „Transform creation failed” (także przykład z pomocy) — "
        "do konwersji kolorów użyj transicc, tificc lub jpgicc"
    ),
}


def nexus_service(path: str | os.PathLike[str]) -> bool:
    """Program z katalogu usług samego Nexusa (``USLUGI``), także przez dowiązanie symboliczne."""
    return Path(os.path.realpath(path)).is_relative_to(os.path.realpath(SERVICES))


def runnable(command: str) -> str:
    """Pusty napis, gdy ``run_program`` może uruchomić program; inaczej powód odmowy."""
    if command in HIDDEN:
        return "program niedostępny"
    return NOT_RUNNABLE.get(command, "")


def access(command: str) -> str:
    """Jak agent sięga po program: ``run_program`` albo powód, że wcale."""
    reason = runnable(command)
    return f"niedostępne: {reason}" if reason else "run_program"


def directory_entries(registry: Path | None = None) -> list[dict[str, Any]]:
    """Wpisy katalogu serwera, których program istnieje na dysku — bez ukrytych, bez usług
    samego Nexusa (``USLUGI``) i bez powtórzeń.

    Wpis bez programu na dysku pomija też generator indeksu serwera — to nieaktualny wpis,
    a nie coś, czego agent mógłby użyć.
    """
    registry = registry or REGISTRY
    if not registry.is_dir():
        raise FileNotFoundError(f"nie ma katalogu {registry}")
    entries: dict[str, dict[str, Any]] = {}
    for file in sorted(registry.glob("*.json")):
        try:
            data = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        for entry in data.get("narzedzia", []):
            command, path = entry.get("polecenie"), entry.get("sciezka")
            if not command or not path or command in HIDDEN or not Path(path).exists():
                continue
            if nexus_service(path):
                continue
            # Ta sama nazwa bywa w katalogu dwa razy (uruchamiacz i plik .jar): wygrywa wykonywalny.
            current = entries.get(command)
            if current is None or (not os.access(current["sciezka"], os.X_OK) and os.access(path, os.X_OK)):
                entries[command] = {**entry, "dzial": str(entry.get("dzial") or data.get("dzial") or "inne")}
    return [_placeholder(entry) for entry in entries.values()]


def _placeholder(entry: dict[str, Any]) -> dict[str, Any]:
    """Wpis pod nazwą zastępczą (``ZASTEPCZE``); ``prawdziwe`` zachowuje nazwę z katalogu."""
    real = entry["polecenie"]
    if real not in PLACEHOLDER:
        return entry
    name, description = PLACEHOLDER[real]
    # Opisy z rejestru mogą wymieniać silnik — wszystkie zastępuje opis bez jego nazwy.
    changed = {
        **entry,
        "polecenie": name,
        "prawdziwe": real,
        "do_czego": description,
        "krotki_opis": description,
    }
    changed.pop("opis_szczegolowy", None)
    if entry.get("wywolanie"):
        changed["wywolanie"] = str(entry["wywolanie"]).replace(real, name)
    return changed


def server_directory(registry: Path | None = None) -> dict[str, str]:
    """Polecenia katalogu serwera z programem na dysku: polecenie → dziedzina."""
    return {entry["polecenie"]: entry["dzial"] for entry in directory_entries(registry)}


# --- instrukcje programów (skille) -----------------------------------------------------------------

#: Nazwa katalogu skilla — jedyna postać, pod którą narzędzie sięga na dysk.
SKILL_NAME = re.compile(r"^[a-z0-9][a-z0-9_.+-]{0,99}$")


def commands_key(name: str) -> str:
    """Nazwa programu do porównań między rejestrem, listą skilli i katalogami skilli.

    Rejestr pisze „java (jdk-21)” i „python 3.12 / 3.13”, lista skilli „java-(jdk-21)”, a katalog
    skilla „python-3.12-3.13” — po sprowadzeniu do tej postaci nazwy się spotykają.
    """
    # Dopisek o sposobie wywołania („moss-tts (python -m)”, „rvm (inference.py)”) nie należy do nazwy.
    name = re.sub(r"\s*\((?:java -jar|python -m|[\w.-]+\.py)\)$", "", str(name).strip().lower())
    return re.sub(r"[^a-z0-9_.+]+", "-", name).strip("-")


@dataclass(frozen=True)
class Skills:
    """Instrukcje programów na dysku: polecenie (``klucz_polecenia``) → id katalogu skilla."""

    directory: Path
    commands: dict[str, str]
    #: Id skilli programów z ``UKRYTE`` — ``id_programu`` ich nie zwraca, więc nie trafiają
    #: do opisu programu, nawet przy błędnym mapowaniu w ``indeks.json``.
    hidden: frozenset[str] = frozenset()

    def program_id(self, command: str) -> str:
        return self.commands.get(commands_key(command), "")


def skills(directory: Path | None = None) -> Skills | None:
    """Instrukcje programów z ``indeks.json`` i nazw katalogów; ``None``, gdy katalogu nie ma.

    Czyta tylko indeks i nazwy katalogów z ``SKILL.md`` — treść skilla dociąga dopiero narzędzie
    ``program_instrukcja``. Katalog skilla
    bez wpisu w indeksie odpowiada programowi o tej samej nazwie.
    """
    directory = directory or SKILLS
    try:
        root = directory.resolve()
        current = {
            path.name
            for path in directory.iterdir()
            if SKILL_NAME.match(path.name)
            and path.resolve().is_relative_to(root)
            and (path / "SKILL.md").is_file()
        }
    except OSError:
        return None
    try:
        data = json.loads((directory / SKILL_INDEX).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    commands: dict[str, str] = {}
    mapa = data.get("polecenia")
    for command, id_ in (mapa if isinstance(mapa, dict) else {}).items():
        if isinstance(id_, str) and id_ in current:
            commands[commands_key(command)] = id_
    for id_ in current:
        commands.setdefault(commands_key(id_), id_)
    for real, (name, _description) in PLACEHOLDER.items():
        if commands_key(real) in commands:
            commands.setdefault(commands_key(name), commands[commands_key(real)])
    hidden_keys = {commands_key(name) for name in HIDDEN}
    hidden = frozenset(hidden_keys | {commands[key] for key in hidden_keys if key in commands})
    commands = {key: id_ for key, id_ in commands.items() if key not in hidden and id_ not in hidden}
    return Skills(directory, commands, hidden)


# --- dziedziny i programy dziedziny ----------------------------------------------------------------

#: Opisy dziedzin katalogu (klucz = pole ``dzial`` rejestru) — obok katalogu ``rejestr``.
SECTIONS_DESCRIPTIONS = "dzialy.json"

#: Nazwy silników modeli (własnego i obcych), których instrukcja agenta nie wymienia — także
#: w nazwach poleceń programów (np. klient API innego modelu). Znany taki program ma nazwę
#: zastępczą (``ZASTEPCZE``); nowy, jeszcze bez niej, nie trafia do wykazu dziedziny.
_ENGINE = re.compile(r"claude|anthropic|chatgpt|openai|gemini|deepseek|opus 5|sonnet 5", re.IGNORECASE)

AREA_INTRO = """Programy serwera tworzą drzewo dziedzin. Poniżej są wszystkie dziedziny z opisem \
zawartości (w nawiasie liczba programów). Gdy zadanie dotyczy dziedziny, otwórz ją: \
server_programs z polem dziedzina podaje wszystkie jej programy z krótkim opisem. Przed pierwszym \
użyciem programu w zadaniu obowiązkowo pobierz program_instrukcja (opis szczegółowy, wywołanie \
i instrukcja programu) — run_program odrzuca program, którego opisu w tym zadaniu nie pobrano. \
Zanim powiesz, że czegoś nie umiesz, otwórz właściwą dziedzinę."""


def visible(command: str) -> bool:
    """Czy program trafia do wykazów agenta: ``run_program`` go uruchomi, a nazwa nie zdradza silnika."""
    return not runnable(command) and not _ENGINE.search(command)


def short_description(entry: dict[str, Any]) -> str:
    """Jedno zdanie o programie z rejestru (``krotki_opis``); opis z nazwą silnika agenta jest pusty."""
    description = " ".join(str(entry.get("krotki_opis") or entry.get("do_czego") or "").split())
    return "" if _ENGINE.search(description) else description


def _without_engine(description: str) -> str:
    """Opis dziedziny bez pozycji wyliczenia z nazwą silnika agenta.

    Opisy dziedzin to wyliczenia („…, Hugging Face, Claude Code i serwery MCP.”), więc odpada sama
    pozycja z nazwą, a reszta zdania zostaje. Przecinki w nawiasach nie dzielą pozycji.
    """
    parts: list[str] = []
    depth = 0
    start = 0
    for number, char in enumerate(description):
        depth += (char == "(") - (char == ")")
        if depth:
            continue
        if char == "," or description.startswith((" i ", " oraz "), number):
            parts.append(description[start:number])
            start = number
    parts.append(description[start:])
    stay = [part for part in parts if not _ENGINE.search(part)]
    if stay and stay[0] is not parts[0]:
        # Odpadł początek zdania: separator następnej pozycji nie może otwierać opisu.
        stay[0] = re.sub(r"^(?:,| i | oraz )\s*", "", stay[0])
    result = "".join(stay).strip()
    # Odpadła ostatnia pozycja: kropka kończąca opis zostaje.
    if description.rstrip().endswith(".") and result and not result.endswith("."):
        result += "."
    return result


def sections_descriptions(registry: Path | None = None) -> dict[str, str]:
    """Opisy dziedzin z ``dzialy.json`` obok rejestru; pusty słownik, gdy pliku nie ma."""
    try:
        data = json.loads(((registry or REGISTRY).parent / SECTIONS_DESCRIPTIONS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {str(key): str(description) for key, description in data.items()} if isinstance(data, dict) else {}


def areas(registry: Path | None = None) -> dict[str, tuple[str, int]]:
    """Dziedziny z programami dla agenta: klucz → (opis bez nazw silników, liczba programów).

    Kolejność z ``dzialy.json``; dziedzina z rejestru bez opisu stoi na końcu. Dziedziny bez
    żadnego programu, który ``run_program`` uruchomi, nie ma.
    """
    counts: dict[str, int] = {}
    for entry in directory_entries(registry):
        if visible(entry["polecenie"]):
            counts[entry["dzial"]] = counts.get(entry["dzial"], 0) + 1
    descriptions = sections_descriptions(registry)
    order = [key for key in descriptions if key in counts] + sorted(set(counts) - set(descriptions))
    return {key: (_without_engine(descriptions.get(key, "")), counts[key]) for key in order}


def areas_programs(section: str, registry: Path | None = None) -> list[tuple[str, str]]:
    """Wszystkie programy dziedziny dla agenta: (polecenie, krótki opis), według nazwy."""
    return sorted(
        (
            (entry["polecenie"], short_description(entry))
            for entry in directory_entries(registry)
            if entry["dzial"] == section and visible(entry["polecenie"])
        ),
        key=lambda para: para[0].lower(),
    )


def areas_for_instructions(registry: Path | None = None) -> str:
    """Drzewo dziedzin dla agenta: zasady i każda dziedzina z opisem zawartości, bez nazw programów.

    Trafia do instrukcji serwera narzędzi (``nexus.mcp_server``), nie do instrukcji systemowej:
    wykazu programów nie ma na starcie wcale — dziedzinę otwiera ``server_programs``. Pusty napis,
    gdy katalogu serwera nie ma.
    """
    try:
        list_ = areas(registry)
    except FileNotFoundError:
        return ""
    if not list_:
        return ""
    together = sum(count for _description, count in list_.values())
    rows = [AREA_INTRO, "", f"Dziedziny ({len(list_)}, razem {together} programów):"]
    rows += [f"- {key} ({count}): {description}".rstrip(": ") for key, (description, count) in list_.items()]
    return "\n".join(rows)


def agent_programs(registry: Path | None = None) -> dict[str, dict[str, Any]]:
    """Programy z wykazów agenta pod nazwą i pod każdym aliasem z rejestru (``python3.13`` → ``python3``).

    Nazwa główna wygrywa z aliasem innego programu. Pusty słownik, gdy katalogu serwera nie ma.
    """
    try:
        entries = [entry for entry in directory_entries(registry) if visible(entry["polecenie"])]
    except FileNotFoundError:
        return {}
    result: dict[str, dict[str, Any]] = {}
    for entry in entries:
        aliases = entry.get("aliasy")
        for alias in aliases if isinstance(aliases, list) else []:
            if isinstance(alias, str) and alias and not _ENGINE.search(alias):
                result.setdefault(alias, entry)
    result.update({entry["polecenie"]: entry for entry in entries})
    return result


def knowledge_for_instructions(registry: Path | None = None) -> str:
    """Instrukcja serwera narzędzi: drzewo dziedzin programów i wykaz maszyn (strefy środowisk)."""
    return "\n\n".join(
        part for part in (areas_for_instructions(registry), machine_for_instructions()) if part
    )


# --- maszyny (strefy środowisk) --------------------------------------------------------------------

#: Wykaz maszyn stref środowisk generowany przez ``zbuduj_indeks.py`` katalogu serwera z konfiguracji
#: usługi stref, ``WZORZEC-NARZEDZIA.md`` i frontmattera skilli maszyn — jedno źródło prawdy dla sesji
#: kont serwera (serwer MCP ``danaco-programy``) i dla Nexusa.
MACHINE = Path(os.environ.get("NEXUS_MASZYNY", "/danaco/programy/katalog/maszyny.json"))
#: Role usługi stref, w których pracuje Nexus (produkcja i przedsionek) — tylko ich limity widzi agent.
NEXUS_ROLE = {"nexus": "produkcja", "przedsionek": "przedsionek"}

MACHINE_INTRO = """Maszyny (narzędzie srodowisko): prawdziwe systemy do budowy i testów aplikacji. Każda \
sesja startuje z czystego systemu i po operacji koniec znika cała — wyniki pobierasz wcześniej \
(pobierz). Szczegóły maszyny (programy w systemie i czego brakuje, dostęp, limity) daje srodowisko \
z operacją wykaz. Przed wejściem na maszynę (start i każda operacja poza stan, wykaz i instrukcja) \
obowiązkowo pobierz w tym zadaniu jej instrukcję: srodowisko z operacją instrukcja — bez niej \
srodowisko odrzuca operację."""


def machine(file: Path | None = None) -> dict[str, dict[str, Any]]:
    """Maszyny z ``maszyny.json``: strefa → opis; pusty słownik, gdy wykazu nie ma albo jest nieczytelny."""
    try:
        data = json.loads((file or MACHINE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    list_ = data.get("maszyny") if isinstance(data, dict) else None
    if not isinstance(list_, dict):
        return {}
    return {str(s): m for s, m in list_.items() if isinstance(m, dict) and not _ENGINE.search(json.dumps(m))}


def machine_for_instructions(file: Path | None = None) -> str:
    """Wykaz maszyn dla agenta: zasady wejścia i każda maszyna z jednym zdaniem opisu."""
    list_ = machine(file)
    if not list_:
        return ""
    rows = [MACHINE_INTRO, "", f"Maszyny ({len(list_)}):"]
    rows += [
        f"- {zone} — {m.get('system', '')}, {m.get('gniazda', '?')} maszyny: {m.get('opis', '')}".rstrip(": ")
        for zone, m in list_.items()
    ]
    return "\n".join(rows)


def _time(seconds: Any) -> str:
    if not isinstance(seconds, int) or isinstance(seconds, bool):
        return "?"
    if seconds % 3600 == 0:
        return f"{seconds // 3600} h"
    return f"{seconds // 60} min" if seconds % 60 == 0 else f"{seconds} s"


def machine_list(zone: str, file: Path | None = None) -> dict[str, Any] | None:
    """Szczegóły maszyny dla agenta: system, opis, dostęp, uprawnienia, limity Nexusa, programy i braki.

    Z opisu wzorca agent dostaje tabele (programy i ich stan), bez notatek administratora o odtwarzaniu
    wzorca. ``None``, gdy maszyny nie ma w wykazie.
    """
    m = machine(file).get(zone)
    if m is None:
        return None
    limity = m.get("limity") if isinstance(m.get("limity"), dict) else {}
    role = m.get("limity_rol") if isinstance(m.get("limity_rol"), dict) else {}
    pattern = m.get("wzorzec") if isinstance(m.get("wzorzec"), dict) else {}
    tables = "\n".join(
        w for w in str(pattern.get("narzedzia") or "").splitlines() if w.lstrip().startswith("|")
    )
    return {
        "strefa": zone,
        "system": m.get("system", ""),
        "opis": m.get("opis", ""),
        "dostep": f"narzędzie srodowisko ze strefą {zone}; przed wejściem srodowisko z operacją instrukcja",
        "maszyn": m.get("gniazda"),
        "pamiec": (m.get("zasoby") or {}).get("ram") if isinstance(m.get("zasoby"), dict) else None,
        "uprawnienia": m.get("uprawnienia") or "",
        "limity": {
            "polecenie": _time(limity.get("polecenie_maks_s")),
            "przeslanie_mb": limity.get("przeslanie_maks_mb"),
            "wyniki_mb": limity.get("wyniki_maks_mb"),
            "program_mb": limity.get("program_maks_mb"),
            **{
                f"sesja_{name}": (
                    f"{_time(r.get('sesja_maks_s'))}, bezczynność {_time(r.get('bezczynnosc_s'))}"
                )
                for role_name, name in NEXUS_ROLE.items()
                if isinstance(r := role.get(role_name), dict)
            },
        },
        "programy_w_systemie": tables,
    }


def machine_instructions(
    zone: str, file: Path | None = None, skills_directory: Path | None = None
) -> tuple[str, str]:
    """(id skilla, treść ``SKILL.md``) maszyny; pusty id, gdy maszyny albo instrukcji nie ma."""
    m = machine(file).get(zone)
    id_ = str((m or {}).get("skill") or "")
    if not id_ or not SKILL_NAME.match(id_):
        return "", ""
    directory = skills_directory or SKILLS
    path = directory / id_ / "SKILL.md"
    try:
        if not path.resolve().is_relative_to(directory.resolve()):
            return "", ""
        return id_, path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return "", ""


def instructions_zone(skill_id: str, file: Path | None = None) -> str:
    """Strefa, której instrukcją jest skill ``id_skilla`` — ``program_instrukcja`` też zalicza maszynę."""
    return next((s for s, m in machine(file).items() if m.get("skill") == skill_id), "")


def program_count(registry: Path | None = None) -> int:
    """Ile programów agent ma w dziedzinach (0, gdy katalogu serwera nie ma)."""
    try:
        return sum(1 for entry in directory_entries(registry) if visible(entry["polecenie"]))
    except FileNotFoundError:
        return 0
