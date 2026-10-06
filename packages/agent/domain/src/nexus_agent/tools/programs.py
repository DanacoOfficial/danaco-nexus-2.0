"""Wszystkie programy serwera w rozmowie: spis i uruchamianie w piaskownicy.

Na serwerze stoi ponad 500 programów (``/danaco/programy``). Nexus ma do użycia wszystkie,
nie tylko te z własnym narzędziem, a agent nie dostaje gotowców robiących pracę za model:
drzewo dziedzin ma w instrukcji serwera narzędzi (``program_catalog.dziedziny_dla_instrukcji``)
i sam z programów korzysta tutaj. Domykają to trzy narzędzia:

* ``server_programs`` — otwarta dziedzina: wszystkie jej programy z krótkim opisem (albo wyszukiwanie
  po zadaniu we wszystkich dziedzinach);
* ``program_instrukcja`` — opis szczegółowy programu z rejestru i jego pełna instrukcja (skill
  z ``katalog/skille``: ``SKILL.md``, a na żądanie plik z ``references/``);
* ``run_program`` — uruchomienie programu na kopiach plików użytkownika w piaskownicy z siecią
  tylko przez pośrednika, jak powłoka trybu Kod: widzi katalog roboczy, programy serwera
  i biblioteki systemu. Agentowi uruchamia tylko programy, których opis pobrał w tym zadaniu
  (``program_instrukcja``) — wprost i w skryptach powłoki.

Granicy pilnuje piaskownica, nie wykaz programów — ``bash`` i ``python`` też są programami
serwera, więc wykaz odmów (``program_catalog.NIEURUCHAMIALNE``) zatrzymuje tylko to, co
w piaskownicy nie ma sensu (usługi w tle, programy wyłącznie okienkowe). Katalog domowy
programu jest ukrytym podkatalogiem katalogu roboczego: wspólny dla kont zbierałby profile,
historie i wykazy ostatnich plików jednego klienta i pokazywał je następnemu.

Wyniki zbiera proces roboczy, już poza piaskownicą, więc bierze wyłącznie zwykłe pliki:
dowiązanie symboliczne utworzone przez program wskazywałoby na pliki serwera widziane
stąd, a nie z piaskownicy.

Narzędzie może uruchomić modele o licencji niekomercyjnej (m.in. F5-TTS, InsightFace, Wav2Lip),
dlatego stoi w ``doctor.NARZEDZIA_NIEKOMERCYJNE``. Kolejka ciężkich modeli widzi tylko programy
wywołane wprost; model uruchomiony ze skryptu ``bash`` omija ją.
"""

from __future__ import annotations

import contextlib
import difflib
import fnmatch
import hashlib
import os
import re
import shlex
import shutil
import stat
import threading
import time
import unicodedata
import uuid
import zipfile
from pathlib import Path
from typing import Any

import pymupdf
from PIL import Image
from pydantic import Field

from nexus_agent.creative.sites import SiteError, site_store
from nexus_agent.engine.code_workspaces import account_project
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.sandbox import (
    bwrap,
    bwrap_constants,
    bwrap_overlay,
    bwrap_runtime,
    network_proxy,
    provenance,
    sandbox_environment,
)
from nexus_agent.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)
from nexus_agent.tools.common import heavy_model, render_pdf_page, safe_name, unique_name

#: Programy liczące ciężkimi modelami: idą przez kolejkę jednego modelu naraz. Rozpoznawane
#: w poleceniu, argumentach i skryptach z pliki_tekstowe — ciężki model wołany ze skryptu bash
#: też zajmuje pamięć serwera.
HEAVY = (
    "sd-cpp",
    "audiocpp-",
    "acestep-",
    "sam3",
    "docling",
    "whisperx",
    "demucs",
    "blender",
    "colmap",
    "DensifyPointCloud",
    "llama-",
    "diffusers-cli",
    "realesrgan",
    "danaco-twarze",
    # Modele językowe i wizyjne za nakładkami (llama.cpp, CTranslate2): kilka GB i 16 wątków,
    # więc już dwa naraz zajmują cały procesor serwera.
    "ocr-vlm",
    "bielik",
    "pllum",
    "moondream",
    "madlad",
    # Programy bez własnego polecenia: środowisko Pythona albo skrypt w katalogu programu
    # (serwer nie ma uruchamiaczy python-*, moss-tts, comfyui, rife, rvm ani wav2lip).
    "comfyui",
    "moss_tts",
    "practical-rife",
    "robustvideomatting",
    "wav2lip",
)
#: Środowiska Pythona z ciężkimi modelami: nazwy z katalogu (``python (lektor-chatterbox)``) i ze starego
#: układu (``/danaco/programy/srodowiska/<nazwa>/bin/python``).
HEAVY_ENVIRONMENTS = (
    "awatar-", "lektor-", "glos", "ocena", "3d", "obrazy", "stable-audio", "twarze", "wideo",
)  # fmt: skip
#: Te same środowiska w układzie według dziedzin: katalog środowiska pod /danaco/programy.
HEAVY_DIRS = (
    "wideo/awatary/", "dzwiek/lektor/", "dzwiek/muzyka/", "dzwiek/konwersja-glosu/", "obraz/ocena/",
    "3d/python-3d/", "obraz/python-obrazy/", "obraz/twarze/", "wideo/python-wideo/",
)  # fmt: skip
#: Ciężkie programy rozpoznawane jako całe słowo, nie przedrostek (``CIEZKIE``): ``pbrt``
#: renderuje na wszystkich rdzeniach, a ``pbrt-imgtool`` tylko przelicza obraz; plik
#: ``florence2_opis.py`` w argumentach nie jest wywołaniem modelu.
HEAVY_WHOLE_NAMES = (
    # Modele obrazu, OCR i mowy za nakładkami: florence2 ok. 5 GB, PaddleOCR (także
    # pp_structurev3) kilka GB na 16 wątkach, pycaps z transkrypcją whisper turbo.
    "florence2",
    "easyocr",
    "paddleocr",
    "python-paddleocr",
    "pycaps",
    # Render i kompozycja na wszystkich rdzeniach oraz SonarQube (JVM ok. 2,9 GB).
    "pbrt",
    "python-bpy",
    "NatronRenderer",
    "sonarqube",
)
_HEAVY_PATTERN = re.compile(
    r"(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in HEAVY)
    + r")|(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(name) for name in HEAVY_WHOLE_NAMES)
    + r")(?![\w.-])|(?:/srodowiska/|python \()(?:"
    + "|".join(re.escape(name) for name in HEAVY_ENVIRONMENTS)
    + r")|/danaco/programy/(?:"
    + "|".join(re.escape(directory) for directory in HEAVY_DIRS)
    + r")"
)
#: Katalogi, z których ``run_program`` przyjmuje program podany pełną ścieżką.
PROGRAM_DIRECTORIES = ("/danaco/programy/", "/usr/bin/", "/usr/local/bin/")
#: Wszystkie kody wyjścia wracają do modelu: wiele programów kończy się kodem różnym od zera
#: przy samych ostrzeżeniach. Błędem jest dopiero brak wyniku, sygnał albo limit czasu.
ALL_CODES = tuple(range(256))
#: Szkic strony (``strona``) i projekt modułu Kod (``projekt``) w katalogu roboczym programu.
SITE_DIRECTORY = "strona"
REAL_RM = "/usr/bin/rm"
PROJECT_DIRECTORY = "projekt"
MAX_RESULTS = 40
MAX_RESULT_SIZE = 1536 * 1024 * 1024
MAX_TEKSTOW = 200_000
MAX_OUTPUT = 6000
#: Limit czasu jednego kroku oznaczania wyników jako treści AI (``pochodzenie``).
MARKING_S = 120
#: Wyjście programu idzie do plików w ukrytym katalogu domowym, a nie do potoku: potok
#: trzymałby całe wyjście w pamięci procesu roboczego (``cat`` dużego pliku, ``yes``).
#: Przekaźnik pośrednika sieci startuje wcześniej — w poleceniu z ``network_proxy.Lacze``.
SHELL_BINARY = "/usr/bin/bash"
REDIRECT = 'exec "$0" "$@" >"$HOME/wyjscie.log" 2>"$HOME/bledy.log"'
#: Środowisko systemu (``sandbox_environment.program_environment``): pełny PATH i położenia SDK. Proces
#: roboczy ma krótszy PATH, więc skrypt nie znajdował po nazwie m.in. pythona, javy, blendera
#: i narzędzi Rusta, a ``rustup`` bez ``RUSTUP_HOME`` nie wybierał wersji.
_system_environment = sandbox_environment.system_environment
#: Pamięci podręczne serwera (modele, moduły Go, wspólne zależności Gradle i Mavena) — do odczytu.
CACHE_MEMORY = bwrap_constants.SERVER_MEMORY
MAX_PREVIEWS = 4
PREVIEW = 1024
IMAGES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"})
FILE_NAME = re.compile(r"^[\w\-. ]{1,100}$")


def _without_diacritics(text: str) -> str:
    """Tekst bez polskich znaków i wielkich liter — katalog serwera pisany jest bez ogonków."""
    text = text.lower().replace("ł", "l")
    return "".join(char for char in unicodedata.normalize("NFKD", text) if not unicodedata.combining(char))


def _core(word: str) -> str:
    """Słowo bez końcówki fleksyjnej: „nuty” trafia w „nut”, „zdjęcia” w „zdjec”."""
    if len(word) >= 7:
        return word[:-2]
    if len(word) >= 4:
        return word[:-1]
    return word


# --- spis ----------------------------------------------------------------------------------------


class ListInput(ToolInput):
    area: str = Field(
        "",
        max_length=40,
        description="Dziedzina do otwarcia (klucz z drzewa dziedzin, np. dzwiek, wideo, dokumenty): "
        "wszystkie jej programy z krótkim opisem. Puste razem z szukaj — drzewo dziedzin.",
    )
    search: str = Field(
        "",
        max_length=120,
        description="Nazwa programu albo zadanie, np. 'nuty', 'midi', 'raw', 'hdr', 'pdf', 'cad', 'napisy' — "
        "programy z krótkim opisem i dziedziną.",
    )
    limit: int = Field(25, ge=1, le=80, description="Ile pozycji zwrócić przy szukaniu.")


def _position(entry: dict[str, Any]) -> dict[str, str]:
    return {"program": entry["polecenie"], "opis": program_catalog.short_description(entry)}


@registry.register(
    "server_programs",
    """Katalog programów serwera – ponad 500 pozycji w dziedzinach: grafika i zdjęcia, dźwięk i muzyka,
nuty i MIDI, wideo, 3D i CAD, dokumenty, druk, OCR, dane, kod. Z polem dziedzina otwiera dziedzinę:
wszystkie jej programy z krótkim opisem. Z polem szukaj wyszukuje programy po nazwie albo zadaniu
we wszystkich dziedzinach. Bez pól podaje drzewo dziedzin z opisem zawartości. Opis szczegółowy
programu i sposób wywołania daje program_instrukcja — obowiązkowo przed pierwszym użyciem programu
w zadaniu.""",
    ListInput,
)
def server_programs(ctx: ToolContext, args: ListInput) -> ToolResult:
    try:
        areas = program_catalog.areas()
        entries = [w for w in program_catalog.directory_entries() if program_catalog.visible(w["polecenie"])]
    except FileNotFoundError as error:
        raise ToolError("Katalog programów serwera jest niedostępny.") from error
    area = args.area.strip().lower()
    if area:
        if area not in areas:
            raise ToolError(f"Nie ma dziedziny „{args.area}”. Dziedziny: {', '.join(areas)}.")
        description, _count = areas[area]
        programs = [{"program": name, "opis": short} for name, short in program_catalog.areas_programs(area)]
        return ToolResult(
            {"dziedzina": area, "opis": description, "programow": len(programs), "programy": programs},
            f"Dziedzina {area}: {len(programs)} programów",
        )
    phrase = _without_diacritics(args.search.strip())
    if not phrase:
        tree = {key: {"opis": description, "programow": count} for key, (description, count) in areas.items()}
        return ToolResult(
            {"programow": len(entries), "dziedziny": tree, "wskazowka": "Otwórz dziedzinę polem dziedzina."},
            f"Programy serwera: {len(entries)} w {len(tree)} dziedzinach",
        )

    cores = [_core(word) for word in re.split(r"[\s,;]+", phrase) if word]
    hits: list[tuple[int, dict[str, Any]]] = []
    for entry in entries:
        name = _without_diacritics(entry["polecenie"])
        content = _without_diacritics(
            " ".join(
                [
                    program_catalog.short_description(entry),
                    entry.get("do_czego", ""),
                    " ".join(entry.get("kiedy_uzywac") or []),
                ]
            )
        )
        points = 10 * (name == phrase) + sum(3 * (core in name) + (core in content) for core in cores)
        if points:
            hits.append((points, entry))
    hits.sort(key=lambda para: (-para[0], para[1]["polecenie"].lower()))
    result = [{**_position(entry), "dziedzina": entry["dzial"]} for _points, entry in hits[: args.limit]]
    return ToolResult(
        {"szukaj": args.search, "znalezione": len(hits), "programy": result},
        f"Programy serwera: „{args.search}” — {len(hits)} pozycji",
    )


# --- instrukcja programu ---------------------------------------------------------------------------

#: Najwięcej znaków instrukcji w jednej odpowiedzi; dłuższą model czyta dalej polem ``od``.
MAX_INSTRUCTIONS = 40_000
#: Katalogi skilla, których pliki nie są instrukcją (próbki z testów autora skilla).
SKIPPED_IN_SKILL = frozenset({"proby"})
MAX_EXTRA = 50


class InstructionsInput(ToolInput):
    name: str = Field(
        min_length=1,
        max_length=100,
        description="Nazwa programu z dziedziny (np. magick, darktable-cli, sox) albo id instrukcji "
        "wspólnej kilku programów (pole `instrukcja` w odpowiedzi, np. postgresql).",
    )
    file: str = Field(
        "",
        max_length=160,
        description="Plik dodatkowy instrukcji z listy `dodatkowe` (np. references/opcje.md). Puste — główna "
        "instrukcja (SKILL.md).",
    )
    od: int = Field(
        0, ge=0, le=10_000_000, description="Od którego znaku czytać (dalszy ciąg długiej instrukcji)."
    )


def _hidden_instructions(instructions: program_catalog.Skills) -> set[str]:
    """Id instrukcji programów ukrytych przed agentem (silnik agenta, kosz, serwer poczty)."""
    return {program_catalog.commands_key(name) for name in program_catalog.HIDDEN} | instructions.hidden


def _visible_commands(instructions: program_catalog.Skills) -> list[str]:
    """Polecenia z instrukcją, które wolno podpowiedzieć — bez wskazujących instrukcję ukrytą."""
    hidden = _hidden_instructions(instructions)
    return sorted(
        key for key, id_ in instructions.commands.items() if key not in hidden and id_ not in hidden
    )


def _instructions_directory(instructions: program_catalog.Skills, name: str) -> tuple[str, Path]:
    """Id i katalog skilla dla nazwy programu albo id; nazwa nigdy nie staje się ścieżką wprost."""
    name = name.strip()
    if "\x00" in name:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    id_ = instructions.program_id(name)
    if not id_ and program_catalog.SKILL_NAME.match(name) and ".." not in name:
        id_ = name if (instructions.directory / name / "SKILL.md").is_file() else ""
    if not id_ or id_ in _hidden_instructions(instructions):
        similar = difflib.get_close_matches(
            program_catalog.commands_key(name), _visible_commands(instructions), n=5
        )
        raise ToolError(
            f"Nie ma instrukcji programu „{name}”."
            + (f" Podobne: {', '.join(similar)}." if similar else "")
            + " Nazwy programów podaje server_programs (otwarta dziedzina albo szukaj)."
        )
    directory = instructions.directory / id_
    # Katalog skilla będący dowiązaniem nie może prowadzić poza katalog skilli (także id z indeks.json).
    if not directory.resolve().is_relative_to(instructions.directory.resolve()):
        raise ToolError(f"Nie ma instrukcji programu „{name}”.")
    return id_, directory


def _instructions_file(directory: Path, id_: str, file: str) -> Path:
    """Plik .md wewnątrz katalogu skilla — ścieżka znormalizowana, bez wyjścia poza katalog."""
    file = file.strip()
    if "\x00" in file:
        raise ToolError("Nazwa pliku instrukcji nie może zawierać znaku NUL.")
    if not file or file == "SKILL.md":
        path = directory / "SKILL.md"
    else:
        parts = file.split("/")
        if "\\" in file or file.startswith("/") or any(part in ("", ".", "..") for part in parts):
            raise ToolError(
                "Plik instrukcji podaj ścieżką względną z listy `dodatkowe`, np. references/opcje.md."
            )
        if not file.lower().endswith(".md"):
            raise ToolError("Instrukcja udostępnia tylko pliki .md — skrypty uruchamiasz przez run_program.")
        path = directory / file
        if len(parts) == 1 and not path.is_file():
            path = directory / "references" / file
    root = directory.resolve()
    real = path.resolve()
    if not real.is_relative_to(root) or not real.is_file() or real.suffix.lower() != ".md":
        raise ToolError(f"Nie ma pliku {file} w instrukcji {id_} — dostępne pliki podaje pole `dodatkowe`.")
    return real


def _skill_files(directory: Path, pattern: str) -> list[str]:
    """Pliki skilla (ścieżki względne) bez ukrytych i bez próbek autora, najwyżej ``MAX_DODATKOWYCH``."""
    root = directory.resolve()
    files = []
    for path in sorted(directory.rglob(pattern)):
        relative = path.relative_to(directory)
        if any(part.startswith(".") or part in SKIPPED_IN_SKILL for part in relative.parts):
            continue
        if not path.resolve().is_relative_to(root):
            continue
        if path.is_file() and relative.as_posix() != "SKILL.md":
            files.append(relative.as_posix())
    return files[:MAX_EXTRA]


#: Pola rejestru, które opis programu podaje obok opisu szczegółowego (sposób wywołania).
CALL_FIELDS = ("wywolanie", "wejscie", "wyjscie", "zaleznosci", "aliasy")


def _program_entry(name: str) -> dict[str, Any] | None:
    """Wpis programu z wykazów agenta po nazwie, aliasie albo zapisie nazwy (``klucz_polecenia``)."""
    programs = program_catalog.agent_programs()
    if name in programs:
        return programs[name]
    key = program_catalog.commands_key(name)
    return next((w for n, w in programs.items() if program_catalog.commands_key(n) == key), None)


def _detailed_description(entry: dict[str, Any]) -> str:
    """Opis szczegółowy z rejestru; wpis bez niego (stary rejestr) składa go z pól opisu."""
    if entry.get("opis_szczegolowy"):
        return str(entry["opis_szczegolowy"])
    parts = [f"Do czego: {entry.get('do_czego') or program_catalog.short_description(entry)}"]
    if entry.get("kiedy_uzywac"):
        parts.append("Kiedy używać: " + "; ".join(map(str, entry["kiedy_uzywac"])))
    if entry.get("kiedy_NIE_uzywac"):
        parts.append(f"Kiedy nie używać: {entry['kiedy_NIE_uzywac']}")
    return "\n".join(parts)


@registry.register(
    "program_instrukcja",
    """Opis programu serwera: opis szczegółowy (do czego, kiedy używać, wywołanie z przykładem,
pułapki) i pełna instrukcja (przepisy krok po kroku, ustawienia jakości, sprawdzanie wyniku).
Obowiązkowo przed pierwszym użyciem programu w zadaniu — run_program odrzuca program, którego opisu
w tym zadaniu nie pobrano. Podaj nazwę programu z dziedziny. Pole `dodatkowe` wymienia dłuższe
materiały (references/…), które czytasz polem plik; skrypty pomocnicze z pola `skrypty` uruchamiasz
przez run_program pełną ścieżką.""",
    InstructionsInput,
)
def program_instrukcja(ctx: ToolContext, args: InstructionsInput) -> ToolResult:
    name = args.name.strip()
    if "\x00" in name:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    entry = _program_entry(name)
    instructions = program_catalog.skills()
    if instructions is None and entry is None:
        raise ToolError(
            "Instrukcji programów nie ma jeszcze na tym serwerze, a programu „"
            + name
            + "” nie ma w katalogu. Nazwy programów podaje server_programs."
        )
    skill: tuple[str, Path] | None = None
    if instructions is not None:
        candidates = [name] + ([str(entry["skill"])] if entry is not None and entry.get("skill") else [])
        for candidate in candidates:
            try:
                skill = _instructions_directory(instructions, candidate)
                break
            except ToolError:
                if entry is None:
                    raise
    data: dict[str, Any] = {}
    if entry is not None and not args.file.strip():
        data = {
            "program": entry["polecenie"],
            "dziedzina": entry["dzial"],
            "opis_szczegolowy": _detailed_description(entry),
            **{field: entry[field] for field in CALL_FIELDS if entry.get(field)},
        }
        if ctx is not None:
            mark_described(ctx.run_id, entry["polecenie"])
    elif entry is None:
        data["uwaga"] = (
            "To instrukcja wspólna kilku programów. Opis programu, którego chcesz użyć, pobierz po jego "
            "nazwie — run_program wymaga go przed pierwszym użyciem programu w zadaniu."
        )
    if skill is None:
        if entry is None:
            raise ToolError(f"Nie ma instrukcji programu „{name}”.")
        data["instrukcja"] = ""
        return ToolResult(data, f"Opis programu {entry['polecenie']}")
    id_, directory = skill
    zone = program_catalog.instructions_zone(id_)
    if zone and ctx is not None and not args.file.strip():
        from nexus_agent.tools import environment

        environment.mark_known(ctx.run_id, zone)
    path = _instructions_file(directory, id_, args.file)
    content = path.read_text(encoding="utf-8", errors="replace")
    file = path.relative_to(directory.resolve()).as_posix()
    data.update(
        {
            "instrukcja": id_,
            "plik": file,
            "znakow": len(content),
            "tresc": content[args.od : args.od + MAX_INSTRUCTIONS],
            "dodatkowe": _skill_files(directory, "*.md"),
            "skrypty": [f"{directory}/{name}" for name in _skill_files(directory, "scripts/*")],
        }
    )
    if args.od + MAX_INSTRUCTIONS < len(content):
        data["ucieto"] = f"dalszy ciąg: program_instrukcja z od = {args.od + MAX_INSTRUCTIONS}"
    title = f"Opis programu {entry['polecenie']}" if entry is not None else f"Instrukcja {id_}"
    return ToolResult(data, f"{title}: {file}")


# --- obowiązek opisu przed użyciem ----------------------------------------------------------------

#: Programy, których opis agent pobrał w danym zadaniu: identyfikator przebiegu → nazwy z rejestru.
#: Serwer narzędzi to jeden proces na zadanie (``nexus.mcp_server``), więc pamięć procesu wystarcza,
#: a klucz przebiegu oddziela zadania także wtedy, gdy proces obsłużyłby ich kilka.
_DESCRIBED: dict[uuid.UUID, set[str]] = {}
_DESCRIBED_LOCK = threading.Lock()

#: Polecenia powłoki, które w skrypcie są spoiwem, a nie programem do nauczenia się: obsługa
#: plików i tekstu, z której składa się prawie każdy skrypt. Wywołane wprost w ``run_program``
#: też wymagają opisu — zwolnienie dotyczy tylko poleceń wewnątrz skryptu.
SCRIPT_BINDER = frozenset(
    "cd echo printf test [ true false pwd mkdir rmdir ls cp mv rm ln cat touch chmod head tail wc "
    "sort uniq cut tr sleep basename dirname seq date tee find grep sed awk xargs stat du realpath "
    "readlink mktemp exit export set source . read wait kill trap shift local return unset".split()
)
#: Powłoki: skrypt w ``-c`` i pliki skryptów z ``pliki_tekstowe`` sprawdza się polecenie po poleceniu.
SHELL = frozenset({"bash", "sh", "dash", "zsh"})
#: Polecenia, po których w skrypcie stoi kolejne polecenie: opcje z wartością i liczba argumentów
#: pozycyjnych przed nim (``timeout 60 ffmpeg …``, ``xvfb-run -a -s "…" krita …``).
WRAPPER: dict[str, tuple[frozenset[str], int]] = {
    "xvfb-run": (frozenset({"-s", "--server-args", "-n", "--server-num", "-e", "--error-file", "-f",
                            "--auth-file", "-p", "--xauth-protocol"}), 0),
    "env": (frozenset({"-u", "--unset", "-C", "--chdir"}), 0),
    "timeout": (frozenset({"-s", "--signal", "-k", "--kill-after"}), 1),
    "nice": (frozenset({"-n", "--adjustment"}), 0),
    "nohup": (frozenset(), 0),
    "stdbuf": (frozenset({"-i", "-o", "-e"}), 0),
    "time": (frozenset(), 0),
    "exec": (frozenset(), 0),
    "command": (frozenset(), 0),
}  # fmt: skip
#: Słowa powłoki, po których dalej stoi polecenie.
SHELL_WORDS = frozenset({"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done"})
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SEPARATORS = frozenset(";&|()\n")


def mark_described(run_id: uuid.UUID, command: str) -> None:
    with _DESCRIBED_LOCK:
        _DESCRIBED.setdefault(run_id, set()).add(command)


def described(run_id: uuid.UUID) -> frozenset[str]:
    with _DESCRIBED_LOCK:
        return frozenset(_DESCRIBED.get(run_id, ()))


def _tokens(script: str) -> list[str]:
    """Słowa i separatory skryptu powłoki; cudzysłowy zostają w jednym słowie."""
    script = script.replace("\r", "").replace("\\\n", " ")
    lekser = shlex.shlex(script, posix=True, punctuation_chars=";&|()")
    # Koniec wiersza kończy polecenie, a „#” nie połyka wiersza: komentarz zjadałby też znak końca
    # wiersza i następne polecenie skleiłoby się z poprzednim, więc uszłoby uwagi.
    lekser.whitespace = " \t"
    lekser.commenters = ""
    try:
        return list(lekser)
    except ValueError:
        # Niedomknięty cudzysłów (np. apostrof w tekście heredoc): słowa odcinków między separatorami.
        return [word for segment in re.split(r"[;&|()\n]", script) for word in [*segment.split(), ";"]]


def script_commands(script: str) -> set[str]:
    """Nazwy poleceń w pozycji polecenia skryptu powłoki, także w ``bash -c '…'`` i za ``xvfb-run``.

    Rozbiór jest przybliżony (bez heredoc i rozwinięć): nadmiar w wyniku to najwyżej prośba
    o opis programu, którego skrypt nie uruchamia, a nie przepuszczenie programu bez opisu.
    """
    result: set[str] = set()
    on_start = True
    wrapper: tuple[frozenset[str], int] | None = None
    option_value = False
    positional = 0
    shell = False
    script_c = False
    for word in _tokens(script):
        if word and set(word) <= _SEPARATORS:
            on_start, wrapper, shell, script_c = True, None, False, False
            continue
        if script_c:
            result |= script_commands(word)
            script_c = False
            continue
        if not on_start:
            script_c = shell and re.fullmatch(r"-[a-z]*c[a-z]*", word) is not None
            continue
        if wrapper is not None:
            options, _ = wrapper
            if option_value:
                option_value = False
                continue
            if word.startswith("-"):
                option_value = word in options
                continue
            if _ASSIGNMENT.match(word):
                continue
            if positional:
                positional -= 1
                continue
            wrapper = None
        if _ASSIGNMENT.match(word) or word in SHELL_WORDS:
            continue
        name = os.path.basename(word)
        if not name:
            continue
        result.add(name)
        if name in WRAPPER:
            wrapper = WRAPPER[name]
            positional = wrapper[1]
            continue
        on_start = False
        shell = name in SHELL
    return result


def _shell_script(name: str, content: str) -> bool:
    first = content.lstrip().split("\n", 1)[0]
    shell = first.startswith("#!") and re.search(r"\b(ba|da|z)?sh\b", first) is not None
    return name.endswith((".sh", ".bash")) or shell


def call_programs(args: StartInput, program: str) -> set[str]:
    """Programy z rejestru, które uruchomi wywołanie: sam program i polecenia jego skryptów powłoki.

    Program podany ścieżką rozpoznaje się po ścieżce z rejestru albo po nazwie pliku. Skrypty
    w innych językach (Python, Node) sprawdza się tylko jako program, który je uruchamia.
    """
    programs = program_catalog.agent_programs()
    after_path = {os.path.realpath(w["sciezka"]): w["polecenie"] for w in programs.values()}
    command = args.command.strip()
    directly = programs.get(command) if "/" not in command else None
    name = directly["polecenie"] if directly else after_path.get(os.path.realpath(program), "")
    if not name and os.path.basename(command) in programs:
        name = programs[os.path.basename(command)]["polecenie"]
    result = {name} if name else set()
    in_script = script_commands(shlex.join([os.path.basename(command), *args.arguments]))
    if in_script & SHELL:
        for file, content in args.text_files.items():
            if _shell_script(file, content) or file in args.arguments:
                in_script |= script_commands(content)
    in_script.discard(os.path.basename(command))
    result |= {programs[n]["polecenie"] for n in in_script - SCRIPT_BINDER if n in programs}
    return result


def _require_description(ctx: ToolContext, args: StartInput, program: str) -> None:
    """Odmowa uruchomienia programu, którego opisu agent w tym zadaniu nie pobrał."""
    missing = sorted(call_programs(args, program) - described(ctx.run_id), key=str.lower)
    if missing:
        calls = ", ".join(f"program_instrukcja(nazwa='{name}')" for name in missing)
        raise ToolError(
            f"Najpierw pobierz opis: {calls}. Opis szczegółowy i instrukcję programu pobierasz "
            "obowiązkowo przed pierwszym użyciem programu w zadaniu; potem uruchom ponownie."
        )


# --- uruchomienie ----------------------------------------------------------------------------------


class StartInput(ToolInput):
    command: str = Field(
        min_length=1,
        max_length=200,
        description="Nazwa programu z dziedziny (server_programs), np. lilypond, darktable-cli, openscad, "
        "bash, środowisko Pythona, np. python-dzwiek, albo pełna ścieżka, np. "
        "/danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python.",
    )
    arguments: list[str] = Field(
        default_factory=list,
        max_length=300,
        description="Argumenty programu. Pliki podajesz samą nazwą — leżą w katalogu roboczym; tam też "
        "zapisuj wyniki (np. -o wynik.pdf).",
    )
    files: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Pliki użytkownika (file_id) kopiowane do katalogu roboczego pod swoimi nazwami.",
    )
    text_files: dict[str, str] = Field(
        default_factory=dict,
        description="Pliki, które piszesz sam: nazwa → treść (źródło .ly, .scad, .csd, .typ, skrypt .sh "
        "albo .py, konfiguracja, dane). Razem do 200 000 znaków.",
    )
    limit_s: int = Field(600, ge=10, le=3600, description="Limit czasu w sekundach.")
    give_back: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Które wyniki oddać (wzorce nazw, np. '*.pdf'); puste = wszystkie nowe "
        "i zmienione pliki.",
    )
    as_zip: bool = Field(
        False,
        description="true = wszystkie wyniki w jednym archiwum ZIP (np. gdy program tworzy cały katalog).",
    )
    to_view: bool = Field(
        False,
        description="true = wyniki tylko do Twojego wglądu (podglądy obrazów w odpowiedzi narzędzia), "
        "bez zapisu w rozmowie: próby, kanały, maski pośrednie, mapy różnic.",
    )
    site: str = Field(
        "",
        max_length=64,
        description="Adres strony z modułu Strony (site_list). Szkic strony trafia do katalogu roboczego "
        "jako strona/, a pliki, które program zmieni, doda albo usunie, wracają do szkicu, gdy program "
        "zakończy się kodem 0 — przed tym zapisuje się wersja strony. Tak układasz stronę z szablonu, "
        "odchudzasz jej zdjęcia, robisz zrzut (chrome), audyt (lighthouse, pa11y na serwerze uruchomionym "
        "w tym samym skrypcie) i poprawiasz pliki hurtem.",
    )
    project: str = Field(
        "",
        max_length=64,
        description="Nazwa projektu z modułu Kod. Projekt jest widoczny w katalogu roboczym jako projekt/ "
        "tylko do odczytu — do kontroli jakości (semgrep, gitleaks, osv-scanner, ruff, typos…) "
        "i budowy do katalogu roboczego. Zmiany w projekcie robi się w trybie Kod.",
    )


def _program(command: str) -> str:
    """Ścieżka programu serwera o tej nazwie albo błąd z podpowiedzią dla modelu."""
    reason = program_catalog.runnable(os.path.basename(command))
    if reason:
        raise ToolError(f"{command}: {reason}.")
    if "/" in command:
        # Środowiska Pythona i skrypty programów nie mają własnej nazwy w PATH
        # (np. /danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python).
        path = os.path.normpath(command)
        if not path.startswith(PROGRAM_DIRECTORIES):
            raise ToolError("Program podany ścieżką musi leżeć w /danaco/programy albo /usr/bin.")
        if not (os.path.isfile(path) and os.access(path, os.X_OK)):
            raise ToolError(f"Nie ma programu {path} — sprawdź ścieżkę w program_instrukcja.")
        if program_catalog.nexus_service(path):
            raise ToolError(f"{command}: program niedostępny.")
        return path
    if command.startswith("."):
        raise ToolError("Podaj nazwę programu ze spisu serwera albo pełną ścieżkę.")
    with contextlib.suppress(FileNotFoundError):
        for entry in program_catalog.directory_entries():
            if entry["polecenie"] != command:
                continue
            if os.path.isfile(entry["sciezka"]) and os.access(entry["sciezka"], os.X_OK):
                return str(entry["sciezka"])
            # Wpis bez własnego polecenia (skrypt albo moduł w katalogu programu, np. ComfyUI,
            # MOSS-TTS): da się go uruchomić tylko tak, jak podaje wywołanie z wykazu.
            if entry.get("wywolanie") and not shutil.which(command, path=_program_path()):
                raise ToolError(
                    f"„{command}” nie ma własnego polecenia — uruchom przez bash -c: {entry['wywolanie']}"
                )
    path = shutil.which(command, path=_program_path())
    if not path:
        raise ToolError(f"Nie ma programu „{command}” — sprawdź nazwę w server_programs.")
    if program_catalog.nexus_service(path):
        raise ToolError(f"{command}: program niedostępny.")
    return path


def _program_path() -> str:
    """PATH, w którym szuka się programów: systemowy, a bez niego — procesu roboczego."""
    return _system_environment().get("PATH") or sandbox_environment.base_environment()["PATH"]


def _heavy(command: str, *texts: str) -> bool:
    return any(_HEAVY_PATTERN.search(text) for text in (command, *texts))


def _input_name(name: str) -> str:
    """Nazwa pliku z rozmowy w katalogu roboczym — taka jak na liście załączników.

    Argumenty idą do programu bez powłoki, więc spacje i nawiasy niczego nie psują; odpadają
    tylko ukośniki (ścieżka), znaki sterujące i kropka na początku (plik ukryty nie wraca).
    """
    clean = re.sub(r"[/\\\x00-\x1f\x7f]", "_", name).lstrip(". ").strip()
    return clean[:150] or "plik"


def _prepare(ctx: ToolContext, args: StartInput, directory: Path) -> list[str]:
    """Kopie plików użytkownika i pliki napisane przez model; zwraca nazwy w katalogu roboczym."""
    used: set[str] = set()
    names: list[str] = []
    for file_id in args.files:
        file = ctx.file(file_id)
        name = unique_name(_input_name(file.name), used)
        shutil.copyfile(file.path, directory / name)
        names.append(name)
    if sum(len(content) for content in args.text_files.values()) > MAX_TEKSTOW:
        raise ToolError(f"Pliki tekstowe razem przekraczają {MAX_TEKSTOW} znaków.")
    for name, content in args.text_files.items():
        if not FILE_NAME.match(name) or name.startswith("."):
            raise ToolError(
                f"Nazwa pliku „{name}” — tylko litery, cyfry, kropka, myślnik i spacja, bez ścieżki."
            )
        if name.lower() in used:
            raise ToolError(f"Plik „{name}” już jest w katalogu roboczym (kopia pliku użytkownika).")
        used.add(name.lower())
        (directory / name).write_text(content, encoding="utf-8")
    return names


def _without_acl(directory: Path) -> None:
    """Zdejmuje ACL z katalogu roboczego, żeby nowe pliki ich nie dziedziczyły.

    Dysk serwera ma domyślne ACL z grupami, których w przestrzeni użytkownika piaskownicy nie ma.
    Program, który kopiuje uprawnienia pliku (``sed -i``, ``cp -p``, ``rsync -a``), kończył się
    wtedy błędem „Invalid argument” — na plikach strony i na każdym innym pliku roboczym.
    """
    for name in ("system.posix_acl_default", "system.posix_acl_access"):
        with contextlib.suppress(OSError):
            os.removexattr(directory, name)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _site_to_directory(ctx: ToolContext, address: str, directory: Path) -> dict[str, str]:
    """Kopia szkicu strony w ``strona/``; zwraca skróty plików, żeby rozpoznać zmiany programu."""
    store = site_store(ctx.settings, ctx.owner_id)
    try:
        store.meta(address)
        files = store.list_files(address)
    except SiteError as error:
        raise ToolError(f"{error} Adresy stron podaje site_list.") from error
    target = directory / SITE_DIRECTORY
    target.mkdir()
    draft = store.draft_dir(address)
    digests: dict[str, str] = {}
    for description in files:
        source, copy = draft / description["path"], target / description["path"]
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, copy)
        digests[description["path"]] = _digest(copy)
    return digests


def _account_project(ctx: ToolContext, name: str, directory: Path) -> Path:
    """Katalog projektu modułu Kod tego konta i pusty punkt montowania ``projekt/``."""
    path = account_project(ctx.settings, name, ctx.owner_id)
    if path is None:
        raise ToolError(f"Projekt „{name}” nie istnieje w module Kod.")
    (directory / PROJECT_DIRECTORY).mkdir()
    return path


def _site_from_directory(
    ctx: ToolContext, address: str, directory: Path, przed: dict[str, str], command: str, code: int
) -> dict[str, Any]:
    """Zmiany programu w ``strona/`` wracają do szkicu przez magazyn stron.

    Magazyn pilnuje typów plików, rozmiaru i limitu strony tak samo jak przy site_write_file;
    plik, którego nie przyjmie, zostaje pominięty z powodem. Przed pierwszą zmianą zapisuje się
    wersja strony, więc każdą zmianę programu cofa jedno przywrócenie wersji.
    """
    root = directory / SITE_DIRECTORY
    po: dict[str, Path] = {}
    if root.is_dir():
        for path in _regular_files(root):
            po[path.relative_to(root).as_posix()] = path
    new = sorted(path for path in po if path not in przed)
    changed = sorted(path for path in po if path in przed and _digest(po[path]) != przed[path])
    deleted = sorted(path for path in przed if path not in po)
    result: dict[str, Any] = {
        "adres": address,
        "nowe": new,
        "zmienione": changed,
        "usuniete": deleted,
        "zapisane": [],
        "pominiete": [],
        "wersja_przed": "",
    }
    if not (new or changed or deleted):
        return result
    if code != 0:
        # Skrypt, który wyczyścił strona/ i padł w połowie, zabrałby ze szkicu całą stronę
        # (w próbie na przedsionku: 87 plików). Zmiany wracają tylko po pracy bez błędu.
        result["niezapisane"] = f"program zakończył się kodem {code} — szkic strony został bez zmian"
        return result
    store = site_store(ctx.settings, ctx.owner_id)
    result["wersja_przed"] = store.snapshot(address, f"przed zmianami programu {command}")["id"]
    for path in [*changed, *new]:
        try:
            store.write_bytes(address, path, po[path].read_bytes())
            result["zapisane"].append(path)
        except SiteError as error:
            result["pominiete"].append({"plik": path, "powod": str(error)})
    for path in deleted:
        try:
            store.delete_file(address, path)
            result["zapisane"].append(path)
        except SiteError as error:
            result["pominiete"].append({"plik": path, "powod": str(error)})
    return result


def _site_changes_description(changes: dict[str, Any]) -> str:
    if not (changes["nowe"] or changes["zmienione"] or changes["usuniete"]):
        return f"strona {changes['adres']} bez zmian"
    if changes.get("niezapisane"):
        return f"strona {changes['adres']}: {changes['niezapisane']}"
    description = (
        f"strona {changes['adres']}: zmienione {len(changes['zmienione'])}, nowe {len(changes['nowe'])}, "
        f"usunięte {len(changes['usuniete'])} (wersja przed zmianą: {changes['wersja_przed']})"
    )
    if changes["pominiete"]:
        description += f", pominięte {len(changes['pominiete'])}"
    return description


def _state(directory: Path) -> dict[str, tuple[int, int]]:
    """Rozmiar i czas zmiany każdego zwykłego pliku — do rozpoznania wyników."""
    state: dict[str, tuple[int, int]] = {}
    for path in _regular_files(directory):
        description = path.lstat()
        state[str(path.relative_to(directory))] = (description.st_size, description.st_mtime_ns)
    return state


def _regular_files(directory: Path) -> list[Path]:
    """Zwykłe pliki katalogu roboczego, bez ukrytych ścieżek, bez wchodzenia w dowiązania."""
    files: list[Path] = []
    for root, directories, names in os.walk(directory, followlinks=False):
        directories[:] = [name for name in directories if not name.startswith(".")]
        for name in names:
            path = Path(root) / name
            if name.startswith(".") or not stat.S_ISREG(path.lstat().st_mode):
                continue
            files.append(path)
    return sorted(files)


def _results(directory: Path, przed: dict[str, tuple[int, int]], patterns: list[str]) -> list[Path]:
    """Pliki nowe i zmienione przez program, zawężone wzorcami.

    Pliki strony (``strona/``) wracają do szkicu strony, a nie do rozmowy; projekt modułu Kod
    (``projekt/``) jest tylko do odczytu i poza piaskownicą jego punkt montowania jest pusty.
    """
    results = []
    for path in _regular_files(directory):
        relative = str(path.relative_to(directory))
        if relative.split("/", 1)[0] in (SITE_DIRECTORY, PROJECT_DIRECTORY):
            continue
        # Baza SQLite „w pamięci” zapisana przez bibliotekę programu jako plik (np. „:memory:.ses”)
        # — nigdy nie jest wynikiem, a w rozmowie wyglądała na zepsuty plik użytkownika.
        if path.name.startswith(":memory:"):
            continue
        description = path.lstat()
        if przed.get(relative) == (description.st_size, description.st_mtime_ns):
            continue
        if patterns and not any(
            fnmatch.fnmatch(path.name, w) or fnmatch.fnmatch(relative, w) for w in patterns
        ):
            continue
        results.append(path)
    return results


def _previews(files: list[Path]) -> list[bytes]:
    """Podglądy do oceny wyniku: kilka obrazów i pierwsza strona pierwszego PDF-u."""
    previews: list[bytes] = []
    for path in files:
        if len(previews) >= MAX_PREVIEWS:
            break
        with contextlib.suppress(Exception):
            if path.suffix.lower() in IMAGES:
                previews.append(image_preview(Image.open(path), PREVIEW))
    pdf = next((path for path in files if path.suffix.lower() == ".pdf"), None)
    if pdf is not None:
        with contextlib.suppress(Exception), pymupdf.open(pdf) as document:
            previews.append(image_preview(render_pdf_page(document, 0, PREVIEW), PREVIEW))
    return previews


def _tail(text: str) -> str:
    text = (text or "").strip()
    return text if len(text) <= MAX_OUTPUT else "…" + text[-MAX_OUTPUT:]


def _file_tail(path: Path) -> str:
    """Koniec dziennika programu — czytany od końca, bez wczytywania całości."""
    try:
        with path.open("rb") as file:
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(max(0, size - 4 * MAX_OUTPUT))
            text = file.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    return _tail(text if size <= 4 * MAX_OUTPUT else "…" + text)


@registry.register(
    "run_program",
    """Uruchamia dowolny z ponad 500 programów serwera na plikach z rozmowy: nuty i MIDI (musescore,
fluidsynth, sfizz_render), zdjęcia RAW i HDR (darktable-cli, rawtherapee-cli, enfuse), filtry obrazu
(gmic, oiiotool), 3D i CAD (openscad, freecadcmd, blender, f3d), dźwięk (rubberband, sox, lame,
środowisko python-dzwiek), PDF (mutool, pdfcpu, gs), skład (typst,
weasyprint) i dane (python, jq, sqlite3).
Działa w piaskownicy jak powłoka, z internetem przez pośrednika: adresy publiczne tak, usługi serwera
i sieci prywatne nie (przeglądarce podaj --proxy-server=http://127.0.0.1:3128). Pliki użytkownika
(file_id) lądują w katalogu roboczym pod nazwami z listy załączników, pliki źródłowe piszesz polem
pliki_tekstowe, a nowe pliki z katalogu roboczego wracają jako wyniki. Kilka programów po kolei złożysz
skryptem bash; program okienkowy uruchom przez xvfb-run -a (Krita i Scribus: xvfb-run -a env
QT_QPA_PLATFORM=xcb …; MuseScore bez ekranu: QT_QPA_PLATFORM=offscreen MU_QT_QPA_PLATFORM=offscreen); usługę
(postgres, qdrant, valkey-server) uruchom w tle w tym samym skrypcie i zatrzymaj przed końcem; opcje
sprawdzisz przez --help. Programy dziedziny podaje server_programs. Przed pierwszym użyciem programu
w zadaniu pobierz jego opis (program_instrukcja) — bez niego program, także wołany w skrypcie bash,
zostanie odrzucony.""",
    StartInput,
)
def run_program(ctx: ToolContext, args: StartInput) -> ToolResult:
    if not bwrap_runtime.available():
        raise ToolError(
            "Programy serwera uruchamiam wyłącznie w piaskownicy, a ta nie działa na tym serwerze. "
            "Zgłoś to — do czasu naprawy tego nie zrobię."
        )
    command = args.command.strip()
    program = _program(command)
    if ctx.description_before_use:
        _require_description(ctx, args, program)
    directory = ctx.output_path("praca").parent / "praca"
    home = directory / ".dom"
    home.mkdir(parents=True)
    _without_acl(directory)
    _without_acl(home)
    # ``rm`` serwera przenosi pliki do kosza /danaco/kosz, którego w piaskownicy nie ma — tu
    # katalog roboczy i tak znika po zadaniu, więc kasowanie ma być zwykłym kasowaniem.
    (home / ".bin").mkdir()
    (home / ".bin" / "rm").symlink_to(REAL_RM)
    # Programy pod nazwą zastępczą (program_catalog.ZASTEPCZE) — skrypt woła je tak jak w wykazie dziedziny.
    with contextlib.suppress(FileNotFoundError):
        for entry in program_catalog.directory_entries():
            if entry.get("prawdziwe"):
                (home / ".bin" / entry["polecenie"]).symlink_to(entry["sciezka"])
    input_ = _prepare(ctx, args, directory)
    site = _site_to_directory(ctx, args.site, directory) if args.site else None
    project = _account_project(ctx, args.project, directory) if args.project else None
    przed = _state(directory)

    bwrap_binary = bwrap_runtime.find_bwrap()
    # Konto próbne bez trwałej pamięci budów: zależności w katalogu zadania.
    memory = None if ctx.guest else sandbox_environment.build_memory(ctx.settings.cache_dir, ctx.owner_id)
    (home / ".bazelrc").write_text(sandbox_environment.bazelrc(memory), encoding="utf-8")
    extra = {
        **sandbox_environment.program_environment(home, memory=memory),
        "HOME": str(home),
        # Krótki ``/tmp`` z piaskownicy: gniazda (Chromium, Xvfb) mają limit 108 bajtów ścieżki.
        "TMPDIR": "/tmp",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        # Piaskownica Chromium w Electronie wymaga uprawnień, których w bwrap nie ma.
        "ELECTRON_DISABLE_SANDBOX": "1",
        # Chrome z --no-sandbox, także wołany po nazwie (``.bin`` stoi pierwszy w PATH).
        **bwrap_overlay.chrome_overlay(home / ".bin"),
    }
    # Wspólny ekran serwera (Xvfb :99) jest poza piaskownicą i nie może być dzielony między
    # konta; program okienkowy dostaje własny ekran przez xvfb-run -a.
    for name in ("DISPLAY", "XAUTHORITY"):
        extra.pop(name, None)
    extra["PATH"] = f"{home / '.bin'}:{_program_path()}"
    # Gradle bierze przekaźnik sieci z gradle.properties (network_proxy.WLASCIWOSCI_JAVY).
    sandbox_environment.gradle_settings(Path(extra["GRADLE_USER_HOME"]))
    # Zapis Fluttera (blokada, katalogi robocze wtyczki Gradle) do katalogu zadania — bez kopii programu.
    copies = bwrap_overlay.sdk_write(home)
    # Sieć tylko przez pośrednika: adresy publiczne na dozwolonych portach tak, usługi i adresy
    # serwera nie — tą samą drogą, którą idą proces CLI agenta i terminal modułu Kod.
    join = network_proxy.Join()
    call = bwrap.command(
        bwrap_binary,
        [SHELL_BINARY, "-c", REDIRECT, program, *args.arguments],
        cwd=directory,
        write=(directory, *((memory,) if memory else ())),
        read=(CACHE_MEMORY,),
        proxy=join,
        process_environment=sandbox_environment.base_environment(extra),
        files=copies,
        directories_only_read=((project, directory / PROJECT_DIRECTORY),) if project else (),
    )
    heavy = _heavy(program, command, *args.arguments, *args.text_files.values())
    queue = heavy_model(ctx, f"Program {command}") if heavy else contextlib.nullcontext()
    start = time.monotonic()
    try:
        with queue, join:
            ctx.progress(f"Uruchamiam {command}…")
            # Środowisko serwera MCP nie wchodzi nawet do procesu bwrap (w środku to ``/proc/1``).
            result = ctx.run_command(
                call,
                timeout=args.limit_s,
                cwd=directory,
                env=bwrap.bwrap_environment(),
                accepted_codes=ALL_CODES,
            )
    except ToolError as error:
        # Komunikat nazywa program, a nie piaskownicę, w której działał.
        raise ToolError(str(error).replace(bwrap_binary, command)) from None
    finally:
        # Katalog łącza znika także wtedy, gdy kolejka ciężkich modeli nie wpuściła programu.
        join.close()
    time_s = round(time.monotonic() - start, 1)

    output, errors = _file_tail(home / "wyjscie.log"), _file_tail(home / "bledy.log")
    site_changes = (
        _site_from_directory(ctx, args.site, directory, site, command, result.returncode)
        if site is not None
        else None
    )
    files = _results(directory, przed, args.give_back)
    if result.returncode != 0 and not files and not (site_changes and site_changes["zapisane"]):
        text = errors or output or _tail(result.stderr) or "bez komunikatu"
        raise ToolError(f"{command} zakończył się kodem {result.returncode}: {text[-1500:]}")
    if len(files) > MAX_RESULTS and not args.as_zip:
        raise ToolError(
            f"Program zostawił {len(files)} plików. Zawęź wyniki polem zwroc albo ustaw jako_zip = true."
        )
    if sum(path.stat().st_size for path in files) > MAX_RESULT_SIZE:
        raise ToolError("Wyniki przekraczają 1,5 GB — zawęź je polem zwroc albo zmniejsz rozdzielczość.")

    # Obraz, wideo i dźwięk z programu generatywnego wracają ze znacznikiem pochodzenia IPTC
    # (AI Act, art. 50 ust. 2). Oznaczanie działa w tej samej piaskownicy co program.
    marked: list[Path] = []
    if (
        files
        and not args.to_view
        and provenance.generative(program, command, *args.arguments, *args.text_files.values())
    ):

        def in_sandbox(arguments: list[str]) -> int:
            marking_call = bwrap.command(
                bwrap_binary,
                arguments,
                cwd=directory,
                write=(directory,),
                process_environment=sandbox_environment.base_environment(extra),
            )
            return ctx.run_command(
                marking_call,
                timeout=MARKING_S,
                cwd=directory,
                env=bwrap.bwrap_environment(),
                accepted_codes=ALL_CODES,
            ).returncode

        ctx.progress("Oznaczam wyniki jako treść wygenerowaną przez AI…")
        marked = provenance.mark(files, directory, in_sandbox)

    used: set[str] = set()
    if args.to_view:
        # Pliki robocze agenta: ogląda je w podglądach, a do rozmowy nie trafiają.
        result_files = []
    elif args.as_zip and files:
        archive = ctx.output_path(f"{safe_name(command, 'wyniki')}-wyniki.zip")
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zip_:
            for path in files:
                zip_.write(path, str(path.relative_to(directory)))
        result_files = [OutputFile(archive, archive.name, f"Wyniki programu {command}")]
    else:
        result_files = [
            OutputFile(path, unique_name(path.name, used), f"Wynik programu {command}") for path in files
        ]
    return ToolResult(
        {
            "program": command,
            "pliki_wejsciowe": input_,
            "kod_wyjscia": result.returncode,
            "czas_s": time_s,
            "pliki": [file.name for file in result_files],
            # Wyniki z metadanymi „treść wygenerowana przez AI” (IPTC DigitalSourceType).
            **({"oznaczone_jako_ai": [file.name for file in marked]} if marked else {}),
            **({"do_wgladu": [str(p.relative_to(directory)) for p in files]} if args.to_view else {}),
            "wyjscie": output,
            "bledy": errors or _tail(result.stderr),
            **({"strona": site_changes} if site_changes is not None else {}),
        },
        f"{command}: kod {result.returncode}, wyników: {len(files)}"
        + (f"; {_site_changes_description(site_changes)}" if site_changes is not None else ""),
        images=_previews(files),
        files=result_files,
    )


__all__ = ["program_instrukcja", "run_program", "server_programs"]
