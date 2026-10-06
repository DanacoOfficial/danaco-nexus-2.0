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

from nexus_agent.sandbox import provenance
from nexus_agent.programs import catalog as program_catalog
from nexus_agent.sandbox import bwrap
from nexus_agent.sandbox import network_proxy
from nexus_agent.engine.code_workspaces import projekt_konta
from nexus_agent.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)
from nexus_agent.tools.common import bezpieczna_nazwa, ciezki_model, render_pdf_page, unique_name
from nexus_agent.creative.sites import SiteError, site_store

#: Programy liczące ciężkimi modelami: idą przez kolejkę jednego modelu naraz. Rozpoznawane
#: w poleceniu, argumentach i skryptach z pliki_tekstowe — ciężki model wołany ze skryptu bash
#: też zajmuje pamięć serwera.
CIEZKIE = (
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
SRODOWISKA_CIEZKIE = (
    "awatar-", "lektor-", "glos", "ocena", "3d", "obrazy", "stable-audio", "twarze", "wideo",
)  # fmt: skip
#: Te same środowiska w układzie według dziedzin: katalog środowiska pod /danaco/programy.
KATALOGI_CIEZKIE = (
    "wideo/awatary/", "dzwiek/lektor/", "dzwiek/muzyka/", "dzwiek/konwersja-glosu/", "obraz/ocena/",
    "3d/python-3d/", "obraz/python-obrazy/", "obraz/twarze/", "wideo/python-wideo/",
)  # fmt: skip
#: Ciężkie programy rozpoznawane jako całe słowo, nie przedrostek (``CIEZKIE``): ``pbrt``
#: renderuje na wszystkich rdzeniach, a ``pbrt-imgtool`` tylko przelicza obraz; plik
#: ``florence2_opis.py`` w argumentach nie jest wywołaniem modelu.
CIEZKIE_CALE_NAZWY = (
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
_WZOR_CIEZKICH = re.compile(
    r"(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(nazwa) for nazwa in CIEZKIE)
    + r")|(?:^|[\s/;&|('\"=])(?:"
    + "|".join(re.escape(nazwa) for nazwa in CIEZKIE_CALE_NAZWY)
    + r")(?![\w.-])|(?:/srodowiska/|python \()(?:"
    + "|".join(re.escape(nazwa) for nazwa in SRODOWISKA_CIEZKIE)
    + r")|/danaco/programy/(?:"
    + "|".join(re.escape(katalog) for katalog in KATALOGI_CIEZKIE)
    + r")"
)
#: Katalogi, z których ``run_program`` przyjmuje program podany pełną ścieżką.
KATALOGI_PROGRAMOW = ("/danaco/programy/", "/usr/bin/", "/usr/local/bin/")
#: Wszystkie kody wyjścia wracają do modelu: wiele programów kończy się kodem różnym od zera
#: przy samych ostrzeżeniach. Błędem jest dopiero brak wyniku, sygnał albo limit czasu.
WSZYSTKIE_KODY = tuple(range(256))
#: Szkic strony (``strona``) i projekt modułu Kod (``projekt``) w katalogu roboczym programu.
KATALOG_STRONY = "strona"
PRAWDZIWY_RM = "/usr/bin/rm"
KATALOG_PROJEKTU = "projekt"
MAX_WYNIKOW = 40
MAX_ROZMIAR_WYNIKOW = 1536 * 1024 * 1024
MAX_TEKSTOW = 200_000
MAX_WYJSCIA = 6000
#: Limit czasu jednego kroku oznaczania wyników jako treści AI (``pochodzenie``).
OZNACZANIE_S = 120
#: Wyjście programu idzie do plików w ukrytym katalogu domowym, a nie do potoku: potok
#: trzymałby całe wyjście w pamięci procesu roboczego (``cat`` dużego pliku, ``yes``).
#: Przekaźnik pośrednika sieci startuje wcześniej — w poleceniu z ``network_proxy.Lacze``.
POWLOKA = "/usr/bin/bash"
PRZEKIERUJ = 'exec "$0" "$@" >"$HOME/wyjscie.log" 2>"$HOME/bledy.log"'
#: Środowisko systemu (``bwrap.srodowisko_programow``): pełny PATH i położenia SDK. Proces
#: roboczy ma krótszy PATH, więc skrypt nie znajdował po nazwie m.in. pythona, javy, blendera
#: i narzędzi Rusta, a ``rustup`` bez ``RUSTUP_HOME`` nie wybierał wersji.
_srodowisko_systemu = bwrap.srodowisko_systemu
#: Pamięci podręczne serwera (modele, moduły Go, wspólne zależności Gradle i Mavena) — do odczytu.
PAMIEC_PODRECZNA = bwrap.PAMIEC_SERWERA
MAX_PODGLADOW = 4
PODGLAD = 1024
OBRAZY = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"})
NAZWA_PLIKU = re.compile(r"^[\w\-. ]{1,100}$")


def _bez_ogonkow(tekst: str) -> str:
    """Tekst bez polskich znaków i wielkich liter — katalog serwera pisany jest bez ogonków."""
    tekst = tekst.lower().replace("ł", "l")
    return "".join(znak for znak in unicodedata.normalize("NFKD", tekst) if not unicodedata.combining(znak))


def _rdzen(slowo: str) -> str:
    """Słowo bez końcówki fleksyjnej: „nuty” trafia w „nut”, „zdjęcia” w „zdjec”."""
    if len(slowo) >= 7:
        return slowo[:-2]
    if len(slowo) >= 4:
        return slowo[:-1]
    return slowo


# --- spis ----------------------------------------------------------------------------------------


class SpisInput(ToolInput):
    dziedzina: str = Field(
        "",
        max_length=40,
        description="Dziedzina do otwarcia (klucz z drzewa dziedzin, np. dzwiek, wideo, dokumenty): "
        "wszystkie jej programy z krótkim opisem. Puste razem z szukaj — drzewo dziedzin.",
    )
    szukaj: str = Field(
        "",
        max_length=120,
        description="Nazwa programu albo zadanie, np. 'nuty', 'midi', 'raw', 'hdr', 'pdf', 'cad', 'napisy' — "
        "programy z krótkim opisem i dziedziną.",
    )
    limit: int = Field(25, ge=1, le=80, description="Ile pozycji zwrócić przy szukaniu.")


def _pozycja(wpis: dict[str, Any]) -> dict[str, str]:
    return {"program": wpis["polecenie"], "opis": program_catalog.krotki_opis(wpis)}


@registry.register(
    "server_programs",
    """Katalog programów serwera – ponad 500 pozycji w dziedzinach: grafika i zdjęcia, dźwięk i muzyka,
nuty i MIDI, wideo, 3D i CAD, dokumenty, druk, OCR, dane, kod. Z polem dziedzina otwiera dziedzinę:
wszystkie jej programy z krótkim opisem. Z polem szukaj wyszukuje programy po nazwie albo zadaniu
we wszystkich dziedzinach. Bez pól podaje drzewo dziedzin z opisem zawartości. Opis szczegółowy
programu i sposób wywołania daje program_instrukcja — obowiązkowo przed pierwszym użyciem programu
w zadaniu.""",
    SpisInput,
)
def server_programs(ctx: ToolContext, args: SpisInput) -> ToolResult:
    try:
        dziedziny = program_catalog.dziedziny()
        wpisy = [w for w in program_catalog.wpisy_katalogu() if program_catalog.widoczny(w["polecenie"])]
    except FileNotFoundError as blad:
        raise ToolError("Katalog programów serwera jest niedostępny.") from blad
    dziedzina = args.dziedzina.strip().lower()
    if dziedzina:
        if dziedzina not in dziedziny:
            raise ToolError(f"Nie ma dziedziny „{args.dziedzina}”. Dziedziny: {', '.join(dziedziny)}.")
        opis, _liczba = dziedziny[dziedzina]
        programy = [
            {"program": nazwa, "opis": krotki}
            for nazwa, krotki in program_catalog.programy_dziedziny(dziedzina)
        ]
        return ToolResult(
            {"dziedzina": dziedzina, "opis": opis, "programow": len(programy), "programy": programy},
            f"Dziedzina {dziedzina}: {len(programy)} programów",
        )
    fraza = _bez_ogonkow(args.szukaj.strip())
    if not fraza:
        drzewo = {klucz: {"opis": opis, "programow": liczba} for klucz, (opis, liczba) in dziedziny.items()}
        return ToolResult(
            {"programow": len(wpisy), "dziedziny": drzewo, "wskazowka": "Otwórz dziedzinę polem dziedzina."},
            f"Programy serwera: {len(wpisy)} w {len(drzewo)} dziedzinach",
        )

    rdzenie = [_rdzen(slowo) for slowo in re.split(r"[\s,;]+", fraza) if slowo]
    trafienia: list[tuple[int, dict[str, Any]]] = []
    for wpis in wpisy:
        nazwa = _bez_ogonkow(wpis["polecenie"])
        tresc = _bez_ogonkow(
            " ".join(
                [
                    program_catalog.krotki_opis(wpis),
                    wpis.get("do_czego", ""),
                    " ".join(wpis.get("kiedy_uzywac") or []),
                ]
            )
        )
        punkty = 10 * (nazwa == fraza) + sum(3 * (rdzen in nazwa) + (rdzen in tresc) for rdzen in rdzenie)
        if punkty:
            trafienia.append((punkty, wpis))
    trafienia.sort(key=lambda para: (-para[0], para[1]["polecenie"].lower()))
    wynik = [{**_pozycja(wpis), "dziedzina": wpis["dzial"]} for _punkty, wpis in trafienia[: args.limit]]
    return ToolResult(
        {"szukaj": args.szukaj, "znalezione": len(trafienia), "programy": wynik},
        f"Programy serwera: „{args.szukaj}” — {len(trafienia)} pozycji",
    )


# --- instrukcja programu ---------------------------------------------------------------------------

#: Najwięcej znaków instrukcji w jednej odpowiedzi; dłuższą model czyta dalej polem ``od``.
MAX_INSTRUKCJI = 40_000
#: Katalogi skilla, których pliki nie są instrukcją (próbki z testów autora skilla).
POMIJANE_W_SKILLU = frozenset({"proby"})
MAX_DODATKOWYCH = 50


class InstrukcjaInput(ToolInput):
    nazwa: str = Field(
        min_length=1,
        max_length=100,
        description="Nazwa programu z dziedziny (np. magick, darktable-cli, sox) albo id instrukcji "
        "wspólnej kilku programów (pole `instrukcja` w odpowiedzi, np. postgresql).",
    )
    plik: str = Field(
        "",
        max_length=160,
        description="Plik dodatkowy instrukcji z listy `dodatkowe` (np. references/opcje.md). Puste — główna "
        "instrukcja (SKILL.md).",
    )
    od: int = Field(
        0, ge=0, le=10_000_000, description="Od którego znaku czytać (dalszy ciąg długiej instrukcji)."
    )


def _ukryte_instrukcje(instrukcje: program_catalog.Skille) -> set[str]:
    """Id instrukcji programów ukrytych przed agentem (silnik agenta, kosz, serwer poczty)."""
    return {program_catalog.klucz_polecenia(nazwa) for nazwa in program_catalog.UKRYTE} | instrukcje.ukryte


def _widoczne_polecenia(instrukcje: program_catalog.Skille) -> list[str]:
    """Polecenia z instrukcją, które wolno podpowiedzieć — bez wskazujących instrukcję ukrytą."""
    ukryte = _ukryte_instrukcje(instrukcje)
    return sorted(
        klucz for klucz, id_ in instrukcje.polecenia.items() if klucz not in ukryte and id_ not in ukryte
    )


def _katalog_instrukcji(instrukcje: program_catalog.Skille, nazwa: str) -> tuple[str, Path]:
    """Id i katalog skilla dla nazwy programu albo id; nazwa nigdy nie staje się ścieżką wprost."""
    nazwa = nazwa.strip()
    if "\x00" in nazwa:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    id_ = instrukcje.id_programu(nazwa)
    if not id_ and program_catalog.NAZWA_SKILLA.match(nazwa) and ".." not in nazwa:
        id_ = nazwa if (instrukcje.katalog / nazwa / "SKILL.md").is_file() else ""
    if not id_ or id_ in _ukryte_instrukcje(instrukcje):
        podobne = difflib.get_close_matches(
            program_catalog.klucz_polecenia(nazwa), _widoczne_polecenia(instrukcje), n=5
        )
        raise ToolError(
            f"Nie ma instrukcji programu „{nazwa}”."
            + (f" Podobne: {', '.join(podobne)}." if podobne else "")
            + " Nazwy programów podaje server_programs (otwarta dziedzina albo szukaj)."
        )
    katalog = instrukcje.katalog / id_
    # Katalog skilla będący dowiązaniem nie może prowadzić poza katalog skilli (także id z indeks.json).
    if not katalog.resolve().is_relative_to(instrukcje.katalog.resolve()):
        raise ToolError(f"Nie ma instrukcji programu „{nazwa}”.")
    return id_, katalog


def _plik_instrukcji(katalog: Path, id_: str, plik: str) -> Path:
    """Plik .md wewnątrz katalogu skilla — ścieżka znormalizowana, bez wyjścia poza katalog."""
    plik = plik.strip()
    if "\x00" in plik:
        raise ToolError("Nazwa pliku instrukcji nie może zawierać znaku NUL.")
    if not plik or plik == "SKILL.md":
        sciezka = katalog / "SKILL.md"
    else:
        czesci = plik.split("/")
        if "\\" in plik or plik.startswith("/") or any(czesc in ("", ".", "..") for czesc in czesci):
            raise ToolError(
                "Plik instrukcji podaj ścieżką względną z listy `dodatkowe`, np. references/opcje.md."
            )
        if not plik.lower().endswith(".md"):
            raise ToolError("Instrukcja udostępnia tylko pliki .md — skrypty uruchamiasz przez run_program.")
        sciezka = katalog / plik
        if len(czesci) == 1 and not sciezka.is_file():
            sciezka = katalog / "references" / plik
    korzen = katalog.resolve()
    prawdziwa = sciezka.resolve()
    if not prawdziwa.is_relative_to(korzen) or not prawdziwa.is_file() or prawdziwa.suffix.lower() != ".md":
        raise ToolError(f"Nie ma pliku {plik} w instrukcji {id_} — dostępne pliki podaje pole `dodatkowe`.")
    return prawdziwa


def _pliki_skilla(katalog: Path, wzorzec: str) -> list[str]:
    """Pliki skilla (ścieżki względne) bez ukrytych i bez próbek autora, najwyżej ``MAX_DODATKOWYCH``."""
    korzen = katalog.resolve()
    pliki = []
    for sciezka in sorted(katalog.rglob(wzorzec)):
        wzgledna = sciezka.relative_to(katalog)
        if any(czesc.startswith(".") or czesc in POMIJANE_W_SKILLU for czesc in wzgledna.parts):
            continue
        if not sciezka.resolve().is_relative_to(korzen):
            continue
        if sciezka.is_file() and wzgledna.as_posix() != "SKILL.md":
            pliki.append(wzgledna.as_posix())
    return pliki[:MAX_DODATKOWYCH]


#: Pola rejestru, które opis programu podaje obok opisu szczegółowego (sposób wywołania).
POLA_WYWOLANIA = ("wywolanie", "wejscie", "wyjscie", "zaleznosci", "aliasy")


def _wpis_programu(nazwa: str) -> dict[str, Any] | None:
    """Wpis programu z wykazów agenta po nazwie, aliasie albo zapisie nazwy (``klucz_polecenia``)."""
    programy = program_catalog.programy_agenta()
    if nazwa in programy:
        return programy[nazwa]
    klucz = program_catalog.klucz_polecenia(nazwa)
    return next((w for n, w in programy.items() if program_catalog.klucz_polecenia(n) == klucz), None)


def _opis_szczegolowy(wpis: dict[str, Any]) -> str:
    """Opis szczegółowy z rejestru; wpis bez niego (stary rejestr) składa go z pól opisu."""
    if wpis.get("opis_szczegolowy"):
        return str(wpis["opis_szczegolowy"])
    czesci = [f"Do czego: {wpis.get('do_czego') or program_catalog.krotki_opis(wpis)}"]
    if wpis.get("kiedy_uzywac"):
        czesci.append("Kiedy używać: " + "; ".join(map(str, wpis["kiedy_uzywac"])))
    if wpis.get("kiedy_NIE_uzywac"):
        czesci.append(f"Kiedy nie używać: {wpis['kiedy_NIE_uzywac']}")
    return "\n".join(czesci)


@registry.register(
    "program_instrukcja",
    """Opis programu serwera: opis szczegółowy (do czego, kiedy używać, wywołanie z przykładem,
pułapki) i pełna instrukcja (przepisy krok po kroku, ustawienia jakości, sprawdzanie wyniku).
Obowiązkowo przed pierwszym użyciem programu w zadaniu — run_program odrzuca program, którego opisu
w tym zadaniu nie pobrano. Podaj nazwę programu z dziedziny. Pole `dodatkowe` wymienia dłuższe
materiały (references/…), które czytasz polem plik; skrypty pomocnicze z pola `skrypty` uruchamiasz
przez run_program pełną ścieżką.""",
    InstrukcjaInput,
)
def program_instrukcja(ctx: ToolContext, args: InstrukcjaInput) -> ToolResult:
    nazwa = args.nazwa.strip()
    if "\x00" in nazwa:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    wpis = _wpis_programu(nazwa)
    instrukcje = program_catalog.skille()
    if instrukcje is None and wpis is None:
        raise ToolError(
            "Instrukcji programów nie ma jeszcze na tym serwerze, a programu „"
            + nazwa
            + "” nie ma w katalogu. Nazwy programów podaje server_programs."
        )
    skill: tuple[str, Path] | None = None
    if instrukcje is not None:
        kandydaci = [nazwa] + ([str(wpis["skill"])] if wpis is not None and wpis.get("skill") else [])
        for kandydat in kandydaci:
            try:
                skill = _katalog_instrukcji(instrukcje, kandydat)
                break
            except ToolError:
                if wpis is None:
                    raise
    dane: dict[str, Any] = {}
    if wpis is not None and not args.plik.strip():
        dane = {
            "program": wpis["polecenie"],
            "dziedzina": wpis["dzial"],
            "opis_szczegolowy": _opis_szczegolowy(wpis),
            **{pole: wpis[pole] for pole in POLA_WYWOLANIA if wpis.get(pole)},
        }
        if ctx is not None:
            oznacz_opisany(ctx.run_id, wpis["polecenie"])
    elif wpis is None:
        dane["uwaga"] = (
            "To instrukcja wspólna kilku programów. Opis programu, którego chcesz użyć, pobierz po jego "
            "nazwie — run_program wymaga go przed pierwszym użyciem programu w zadaniu."
        )
    if skill is None:
        if wpis is None:
            raise ToolError(f"Nie ma instrukcji programu „{nazwa}”.")
        dane["instrukcja"] = ""
        return ToolResult(dane, f"Opis programu {wpis['polecenie']}")
    id_, katalog = skill
    strefa = program_catalog.strefa_instrukcji(id_)
    if strefa and ctx is not None and not args.plik.strip():
        from nexus_agent.tools import environment

        environment.oznacz_poznana(ctx.run_id, strefa)
    sciezka = _plik_instrukcji(katalog, id_, args.plik)
    tresc = sciezka.read_text(encoding="utf-8", errors="replace")
    plik = sciezka.relative_to(katalog.resolve()).as_posix()
    dane.update(
        {
            "instrukcja": id_,
            "plik": plik,
            "znakow": len(tresc),
            "tresc": tresc[args.od : args.od + MAX_INSTRUKCJI],
            "dodatkowe": _pliki_skilla(katalog, "*.md"),
            "skrypty": [f"{katalog}/{nazwa}" for nazwa in _pliki_skilla(katalog, "scripts/*")],
        }
    )
    if args.od + MAX_INSTRUKCJI < len(tresc):
        dane["ucieto"] = f"dalszy ciąg: program_instrukcja z od = {args.od + MAX_INSTRUKCJI}"
    tytul = f"Opis programu {wpis['polecenie']}" if wpis is not None else f"Instrukcja {id_}"
    return ToolResult(dane, f"{tytul}: {plik}")


# --- obowiązek opisu przed użyciem ----------------------------------------------------------------

#: Programy, których opis agent pobrał w danym zadaniu: identyfikator przebiegu → nazwy z rejestru.
#: Serwer narzędzi to jeden proces na zadanie (``nexus.mcp_server``), więc pamięć procesu wystarcza,
#: a klucz przebiegu oddziela zadania także wtedy, gdy proces obsłużyłby ich kilka.
_OPISANE: dict[uuid.UUID, set[str]] = {}
_OPISANE_BLOKADA = threading.Lock()

#: Polecenia powłoki, które w skrypcie są spoiwem, a nie programem do nauczenia się: obsługa
#: plików i tekstu, z której składa się prawie każdy skrypt. Wywołane wprost w ``run_program``
#: też wymagają opisu — zwolnienie dotyczy tylko poleceń wewnątrz skryptu.
SPOIWO_SKRYPTU = frozenset(
    "cd echo printf test [ true false pwd mkdir rmdir ls cp mv rm ln cat touch chmod head tail wc "
    "sort uniq cut tr sleep basename dirname seq date tee find grep sed awk xargs stat du realpath "
    "readlink mktemp exit export set source . read wait kill trap shift local return unset".split()
)
#: Powłoki: skrypt w ``-c`` i pliki skryptów z ``pliki_tekstowe`` sprawdza się polecenie po poleceniu.
POWLOKI = frozenset({"bash", "sh", "dash", "zsh"})
#: Polecenia, po których w skrypcie stoi kolejne polecenie: opcje z wartością i liczba argumentów
#: pozycyjnych przed nim (``timeout 60 ffmpeg …``, ``xvfb-run -a -s "…" krita …``).
OPAKOWANIA: dict[str, tuple[frozenset[str], int]] = {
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
SLOWA_POWLOKI = frozenset({"if", "then", "else", "elif", "do", "while", "until", "!", "{", "}", "fi", "done"})
_PRZYPISANIE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SEPARATORY = frozenset(";&|()\n")


def oznacz_opisany(run_id: uuid.UUID, polecenie: str) -> None:
    with _OPISANE_BLOKADA:
        _OPISANE.setdefault(run_id, set()).add(polecenie)


def opisane(run_id: uuid.UUID) -> frozenset[str]:
    with _OPISANE_BLOKADA:
        return frozenset(_OPISANE.get(run_id, ()))


def _tokeny(skrypt: str) -> list[str]:
    """Słowa i separatory skryptu powłoki; cudzysłowy zostają w jednym słowie."""
    skrypt = skrypt.replace("\r", "").replace("\\\n", " ")
    lekser = shlex.shlex(skrypt, posix=True, punctuation_chars=";&|()")
    # Koniec wiersza kończy polecenie, a „#” nie połyka wiersza: komentarz zjadałby też znak końca
    # wiersza i następne polecenie skleiłoby się z poprzednim, więc uszłoby uwagi.
    lekser.whitespace = " \t"
    lekser.commenters = ""
    try:
        return list(lekser)
    except ValueError:
        # Niedomknięty cudzysłów (np. apostrof w tekście heredoc): słowa odcinków między separatorami.
        return [slowo for odcinek in re.split(r"[;&|()\n]", skrypt) for slowo in [*odcinek.split(), ";"]]


def polecenia_skryptu(skrypt: str) -> set[str]:
    """Nazwy poleceń w pozycji polecenia skryptu powłoki, także w ``bash -c '…'`` i za ``xvfb-run``.

    Rozbiór jest przybliżony (bez heredoc i rozwinięć): nadmiar w wyniku to najwyżej prośba
    o opis programu, którego skrypt nie uruchamia, a nie przepuszczenie programu bez opisu.
    """
    wynik: set[str] = set()
    na_poczatku = True
    opakowanie: tuple[frozenset[str], int] | None = None
    wartosc_opcji = False
    pozycyjne = 0
    powloka = False
    skrypt_c = False
    for slowo in _tokeny(skrypt):
        if slowo and set(slowo) <= _SEPARATORY:
            na_poczatku, opakowanie, powloka, skrypt_c = True, None, False, False
            continue
        if skrypt_c:
            wynik |= polecenia_skryptu(slowo)
            skrypt_c = False
            continue
        if not na_poczatku:
            skrypt_c = powloka and re.fullmatch(r"-[a-z]*c[a-z]*", slowo) is not None
            continue
        if opakowanie is not None:
            opcje, _ = opakowanie
            if wartosc_opcji:
                wartosc_opcji = False
                continue
            if slowo.startswith("-"):
                wartosc_opcji = slowo in opcje
                continue
            if _PRZYPISANIE.match(slowo):
                continue
            if pozycyjne:
                pozycyjne -= 1
                continue
            opakowanie = None
        if _PRZYPISANIE.match(slowo) or slowo in SLOWA_POWLOKI:
            continue
        nazwa = os.path.basename(slowo)
        if not nazwa:
            continue
        wynik.add(nazwa)
        if nazwa in OPAKOWANIA:
            opakowanie = OPAKOWANIA[nazwa]
            pozycyjne = opakowanie[1]
            continue
        na_poczatku = False
        powloka = nazwa in POWLOKI
    return wynik


def _skrypt_powloki(nazwa: str, tresc: str) -> bool:
    pierwszy = tresc.lstrip().split("\n", 1)[0]
    powloka = pierwszy.startswith("#!") and re.search(r"\b(ba|da|z)?sh\b", pierwszy) is not None
    return nazwa.endswith((".sh", ".bash")) or powloka


def programy_wywolania(args: UruchomInput, program: str) -> set[str]:
    """Programy z rejestru, które uruchomi wywołanie: sam program i polecenia jego skryptów powłoki.

    Program podany ścieżką rozpoznaje się po ścieżce z rejestru albo po nazwie pliku. Skrypty
    w innych językach (Python, Node) sprawdza się tylko jako program, który je uruchamia.
    """
    programy = program_catalog.programy_agenta()
    po_sciezce = {os.path.realpath(w["sciezka"]): w["polecenie"] for w in programy.values()}
    polecenie = args.polecenie.strip()
    wprost = programy.get(polecenie) if "/" not in polecenie else None
    nazwa = wprost["polecenie"] if wprost else po_sciezce.get(os.path.realpath(program), "")
    if not nazwa and os.path.basename(polecenie) in programy:
        nazwa = programy[os.path.basename(polecenie)]["polecenie"]
    wynik = {nazwa} if nazwa else set()
    w_skrypcie = polecenia_skryptu(shlex.join([os.path.basename(polecenie), *args.argumenty]))
    if w_skrypcie & POWLOKI:
        for plik, tresc in args.pliki_tekstowe.items():
            if _skrypt_powloki(plik, tresc) or plik in args.argumenty:
                w_skrypcie |= polecenia_skryptu(tresc)
    w_skrypcie.discard(os.path.basename(polecenie))
    wynik |= {programy[n]["polecenie"] for n in w_skrypcie - SPOIWO_SKRYPTU if n in programy}
    return wynik


def _wymagaj_opisu(ctx: ToolContext, args: UruchomInput, program: str) -> None:
    """Odmowa uruchomienia programu, którego opisu agent w tym zadaniu nie pobrał."""
    brak = sorted(programy_wywolania(args, program) - opisane(ctx.run_id), key=str.lower)
    if brak:
        wywolania = ", ".join(f"program_instrukcja(nazwa='{nazwa}')" for nazwa in brak)
        raise ToolError(
            f"Najpierw pobierz opis: {wywolania}. Opis szczegółowy i instrukcję programu pobierasz "
            "obowiązkowo przed pierwszym użyciem programu w zadaniu; potem uruchom ponownie."
        )


# --- uruchomienie ----------------------------------------------------------------------------------


class UruchomInput(ToolInput):
    polecenie: str = Field(
        min_length=1,
        max_length=200,
        description="Nazwa programu z dziedziny (server_programs), np. lilypond, darktable-cli, openscad, "
        "bash, środowisko Pythona, np. python-dzwiek, albo pełna ścieżka, np. "
        "/danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python.",
    )
    argumenty: list[str] = Field(
        default_factory=list,
        max_length=300,
        description="Argumenty programu. Pliki podajesz samą nazwą — leżą w katalogu roboczym; tam też "
        "zapisuj wyniki (np. -o wynik.pdf).",
    )
    pliki: list[str] = Field(
        default_factory=list,
        max_length=50,
        description="Pliki użytkownika (file_id) kopiowane do katalogu roboczego pod swoimi nazwami.",
    )
    pliki_tekstowe: dict[str, str] = Field(
        default_factory=dict,
        description="Pliki, które piszesz sam: nazwa → treść (źródło .ly, .scad, .csd, .typ, skrypt .sh "
        "albo .py, konfiguracja, dane). Razem do 200 000 znaków.",
    )
    limit_s: int = Field(600, ge=10, le=3600, description="Limit czasu w sekundach.")
    zwroc: list[str] = Field(
        default_factory=list,
        max_length=20,
        description="Które wyniki oddać (wzorce nazw, np. '*.pdf'); puste = wszystkie nowe "
        "i zmienione pliki.",
    )
    jako_zip: bool = Field(
        False,
        description="true = wszystkie wyniki w jednym archiwum ZIP (np. gdy program tworzy cały katalog).",
    )
    do_wgladu: bool = Field(
        False,
        description="true = wyniki tylko do Twojego wglądu (podglądy obrazów w odpowiedzi narzędzia), "
        "bez zapisu w rozmowie: próby, kanały, maski pośrednie, mapy różnic.",
    )
    strona: str = Field(
        "",
        max_length=64,
        description="Adres strony z modułu Strony (site_list). Szkic strony trafia do katalogu roboczego "
        "jako strona/, a pliki, które program zmieni, doda albo usunie, wracają do szkicu, gdy program "
        "zakończy się kodem 0 — przed tym zapisuje się wersja strony. Tak układasz stronę z szablonu, "
        "odchudzasz jej zdjęcia, robisz zrzut (chrome), audyt (lighthouse, pa11y na serwerze uruchomionym "
        "w tym samym skrypcie) i poprawiasz pliki hurtem.",
    )
    projekt: str = Field(
        "",
        max_length=64,
        description="Nazwa projektu z modułu Kod. Projekt jest widoczny w katalogu roboczym jako projekt/ "
        "tylko do odczytu — do kontroli jakości (semgrep, gitleaks, osv-scanner, ruff, typos…) "
        "i budowy do katalogu roboczego. Zmiany w projekcie robi się w trybie Kod.",
    )


def _program(polecenie: str) -> str:
    """Ścieżka programu serwera o tej nazwie albo błąd z podpowiedzią dla modelu."""
    powod = program_catalog.uruchamialny(os.path.basename(polecenie))
    if powod:
        raise ToolError(f"{polecenie}: {powod}.")
    if "/" in polecenie:
        # Środowiska Pythona i skrypty programów nie mają własnej nazwy w PATH
        # (np. /danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python).
        sciezka = os.path.normpath(polecenie)
        if not sciezka.startswith(KATALOGI_PROGRAMOW):
            raise ToolError("Program podany ścieżką musi leżeć w /danaco/programy albo /usr/bin.")
        if not (os.path.isfile(sciezka) and os.access(sciezka, os.X_OK)):
            raise ToolError(f"Nie ma programu {sciezka} — sprawdź ścieżkę w program_instrukcja.")
        if program_catalog.usluga_nexusa(sciezka):
            raise ToolError(f"{polecenie}: program niedostępny.")
        return sciezka
    if polecenie.startswith("."):
        raise ToolError("Podaj nazwę programu ze spisu serwera albo pełną ścieżkę.")
    with contextlib.suppress(FileNotFoundError):
        for wpis in program_catalog.wpisy_katalogu():
            if wpis["polecenie"] != polecenie:
                continue
            if os.path.isfile(wpis["sciezka"]) and os.access(wpis["sciezka"], os.X_OK):
                return str(wpis["sciezka"])
            # Wpis bez własnego polecenia (skrypt albo moduł w katalogu programu, np. ComfyUI,
            # MOSS-TTS): da się go uruchomić tylko tak, jak podaje wywołanie z wykazu.
            if wpis.get("wywolanie") and not shutil.which(polecenie, path=_sciezka_programow()):
                raise ToolError(
                    f"„{polecenie}” nie ma własnego polecenia — uruchom przez bash -c: {wpis['wywolanie']}"
                )
    sciezka = shutil.which(polecenie, path=_sciezka_programow())
    if not sciezka:
        raise ToolError(f"Nie ma programu „{polecenie}” — sprawdź nazwę w server_programs.")
    if program_catalog.usluga_nexusa(sciezka):
        raise ToolError(f"{polecenie}: program niedostępny.")
    return sciezka


def _sciezka_programow() -> str:
    """PATH, w którym szuka się programów: systemowy, a bez niego — procesu roboczego."""
    return _srodowisko_systemu().get("PATH") or bwrap.srodowisko()["PATH"]


def _ciezki(polecenie: str, *teksty: str) -> bool:
    return any(_WZOR_CIEZKICH.search(tekst) for tekst in (polecenie, *teksty))


def _nazwa_wejscia(nazwa: str) -> str:
    """Nazwa pliku z rozmowy w katalogu roboczym — taka jak na liście załączników.

    Argumenty idą do programu bez powłoki, więc spacje i nawiasy niczego nie psują; odpadają
    tylko ukośniki (ścieżka), znaki sterujące i kropka na początku (plik ukryty nie wraca).
    """
    czysta = re.sub(r"[/\\\x00-\x1f\x7f]", "_", nazwa).lstrip(". ").strip()
    return czysta[:150] or "plik"


def _przygotuj(ctx: ToolContext, args: UruchomInput, katalog: Path) -> list[str]:
    """Kopie plików użytkownika i pliki napisane przez model; zwraca nazwy w katalogu roboczym."""
    uzyte: set[str] = set()
    nazwy: list[str] = []
    for file_id in args.pliki:
        plik = ctx.file(file_id)
        nazwa = unique_name(_nazwa_wejscia(plik.name), uzyte)
        shutil.copyfile(plik.path, katalog / nazwa)
        nazwy.append(nazwa)
    if sum(len(tresc) for tresc in args.pliki_tekstowe.values()) > MAX_TEKSTOW:
        raise ToolError(f"Pliki tekstowe razem przekraczają {MAX_TEKSTOW} znaków.")
    for nazwa, tresc in args.pliki_tekstowe.items():
        if not NAZWA_PLIKU.match(nazwa) or nazwa.startswith("."):
            raise ToolError(
                f"Nazwa pliku „{nazwa}” — tylko litery, cyfry, kropka, myślnik i spacja, bez ścieżki."
            )
        if nazwa.lower() in uzyte:
            raise ToolError(f"Plik „{nazwa}” już jest w katalogu roboczym (kopia pliku użytkownika).")
        uzyte.add(nazwa.lower())
        (katalog / nazwa).write_text(tresc, encoding="utf-8")
    return nazwy


def _bez_acl(katalog: Path) -> None:
    """Zdejmuje ACL z katalogu roboczego, żeby nowe pliki ich nie dziedziczyły.

    Dysk serwera ma domyślne ACL z grupami, których w przestrzeni użytkownika piaskownicy nie ma.
    Program, który kopiuje uprawnienia pliku (``sed -i``, ``cp -p``, ``rsync -a``), kończył się
    wtedy błędem „Invalid argument” — na plikach strony i na każdym innym pliku roboczym.
    """
    for nazwa in ("system.posix_acl_default", "system.posix_acl_access"):
        with contextlib.suppress(OSError):
            os.removexattr(katalog, nazwa)


def _skrot(sciezka: Path) -> str:
    return hashlib.sha256(sciezka.read_bytes()).hexdigest()


def _strona_do_katalogu(ctx: ToolContext, adres: str, katalog: Path) -> dict[str, str]:
    """Kopia szkicu strony w ``strona/``; zwraca skróty plików, żeby rozpoznać zmiany programu."""
    magazyn = site_store(ctx.settings, ctx.owner_id)
    try:
        magazyn.meta(adres)
        pliki = magazyn.list_files(adres)
    except SiteError as blad:
        raise ToolError(f"{blad} Adresy stron podaje site_list.") from blad
    cel = katalog / KATALOG_STRONY
    cel.mkdir()
    szkic = magazyn.draft_dir(adres)
    skroty: dict[str, str] = {}
    for opis in pliki:
        zrodlo, kopia = szkic / opis["path"], cel / opis["path"]
        kopia.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(zrodlo, kopia)
        skroty[opis["path"]] = _skrot(kopia)
    return skroty


def _projekt_konta(ctx: ToolContext, nazwa: str, katalog: Path) -> Path:
    """Katalog projektu modułu Kod tego konta i pusty punkt montowania ``projekt/``."""
    sciezka = projekt_konta(ctx.settings, nazwa, ctx.owner_id)
    if sciezka is None:
        raise ToolError(f"Projekt „{nazwa}” nie istnieje w module Kod.")
    (katalog / KATALOG_PROJEKTU).mkdir()
    return sciezka


def _strona_z_katalogu(
    ctx: ToolContext, adres: str, katalog: Path, przed: dict[str, str], polecenie: str, kod: int
) -> dict[str, Any]:
    """Zmiany programu w ``strona/`` wracają do szkicu przez magazyn stron.

    Magazyn pilnuje typów plików, rozmiaru i limitu strony tak samo jak przy site_write_file;
    plik, którego nie przyjmie, zostaje pominięty z powodem. Przed pierwszą zmianą zapisuje się
    wersja strony, więc każdą zmianę programu cofa jedno przywrócenie wersji.
    """
    korzen = katalog / KATALOG_STRONY
    po: dict[str, Path] = {}
    if korzen.is_dir():
        for sciezka in _zwykle_pliki(korzen):
            po[sciezka.relative_to(korzen).as_posix()] = sciezka
    nowe = sorted(sciezka for sciezka in po if sciezka not in przed)
    zmienione = sorted(
        sciezka for sciezka in po if sciezka in przed and _skrot(po[sciezka]) != przed[sciezka]
    )
    usuniete = sorted(sciezka for sciezka in przed if sciezka not in po)
    wynik: dict[str, Any] = {
        "adres": adres,
        "nowe": nowe,
        "zmienione": zmienione,
        "usuniete": usuniete,
        "zapisane": [],
        "pominiete": [],
        "wersja_przed": "",
    }
    if not (nowe or zmienione or usuniete):
        return wynik
    if kod != 0:
        # Skrypt, który wyczyścił strona/ i padł w połowie, zabrałby ze szkicu całą stronę
        # (w próbie na przedsionku: 87 plików). Zmiany wracają tylko po pracy bez błędu.
        wynik["niezapisane"] = f"program zakończył się kodem {kod} — szkic strony został bez zmian"
        return wynik
    magazyn = site_store(ctx.settings, ctx.owner_id)
    wynik["wersja_przed"] = magazyn.snapshot(adres, f"przed zmianami programu {polecenie}")["id"]
    for sciezka in [*zmienione, *nowe]:
        try:
            magazyn.write_bytes(adres, sciezka, po[sciezka].read_bytes())
            wynik["zapisane"].append(sciezka)
        except SiteError as blad:
            wynik["pominiete"].append({"plik": sciezka, "powod": str(blad)})
    for sciezka in usuniete:
        try:
            magazyn.delete_file(adres, sciezka)
            wynik["zapisane"].append(sciezka)
        except SiteError as blad:
            wynik["pominiete"].append({"plik": sciezka, "powod": str(blad)})
    return wynik


def _opis_zmian_strony(zmiany: dict[str, Any]) -> str:
    if not (zmiany["nowe"] or zmiany["zmienione"] or zmiany["usuniete"]):
        return f"strona {zmiany['adres']} bez zmian"
    if zmiany.get("niezapisane"):
        return f"strona {zmiany['adres']}: {zmiany['niezapisane']}"
    opis = (
        f"strona {zmiany['adres']}: zmienione {len(zmiany['zmienione'])}, nowe {len(zmiany['nowe'])}, "
        f"usunięte {len(zmiany['usuniete'])} (wersja przed zmianą: {zmiany['wersja_przed']})"
    )
    if zmiany["pominiete"]:
        opis += f", pominięte {len(zmiany['pominiete'])}"
    return opis


def _stan(katalog: Path) -> dict[str, tuple[int, int]]:
    """Rozmiar i czas zmiany każdego zwykłego pliku — do rozpoznania wyników."""
    stan: dict[str, tuple[int, int]] = {}
    for sciezka in _zwykle_pliki(katalog):
        opis = sciezka.lstat()
        stan[str(sciezka.relative_to(katalog))] = (opis.st_size, opis.st_mtime_ns)
    return stan


def _zwykle_pliki(katalog: Path) -> list[Path]:
    """Zwykłe pliki katalogu roboczego, bez ukrytych ścieżek, bez wchodzenia w dowiązania."""
    pliki: list[Path] = []
    for korzen, katalogi, nazwy in os.walk(katalog, followlinks=False):
        katalogi[:] = [nazwa for nazwa in katalogi if not nazwa.startswith(".")]
        for nazwa in nazwy:
            sciezka = Path(korzen) / nazwa
            if nazwa.startswith(".") or not stat.S_ISREG(sciezka.lstat().st_mode):
                continue
            pliki.append(sciezka)
    return sorted(pliki)


def _wyniki(katalog: Path, przed: dict[str, tuple[int, int]], wzorce: list[str]) -> list[Path]:
    """Pliki nowe i zmienione przez program, zawężone wzorcami.

    Pliki strony (``strona/``) wracają do szkicu strony, a nie do rozmowy; projekt modułu Kod
    (``projekt/``) jest tylko do odczytu i poza piaskownicą jego punkt montowania jest pusty.
    """
    wyniki = []
    for sciezka in _zwykle_pliki(katalog):
        wzgledna = str(sciezka.relative_to(katalog))
        if wzgledna.split("/", 1)[0] in (KATALOG_STRONY, KATALOG_PROJEKTU):
            continue
        # Baza SQLite „w pamięci” zapisana przez bibliotekę programu jako plik (np. „:memory:.ses”)
        # — nigdy nie jest wynikiem, a w rozmowie wyglądała na zepsuty plik użytkownika.
        if sciezka.name.startswith(":memory:"):
            continue
        opis = sciezka.lstat()
        if przed.get(wzgledna) == (opis.st_size, opis.st_mtime_ns):
            continue
        if wzorce and not any(
            fnmatch.fnmatch(sciezka.name, w) or fnmatch.fnmatch(wzgledna, w) for w in wzorce
        ):
            continue
        wyniki.append(sciezka)
    return wyniki


def _podglady(pliki: list[Path]) -> list[bytes]:
    """Podglądy do oceny wyniku: kilka obrazów i pierwsza strona pierwszego PDF-u."""
    podglady: list[bytes] = []
    for sciezka in pliki:
        if len(podglady) >= MAX_PODGLADOW:
            break
        with contextlib.suppress(Exception):
            if sciezka.suffix.lower() in OBRAZY:
                podglady.append(image_preview(Image.open(sciezka), PODGLAD))
    pdf = next((sciezka for sciezka in pliki if sciezka.suffix.lower() == ".pdf"), None)
    if pdf is not None:
        with contextlib.suppress(Exception), pymupdf.open(pdf) as dokument:
            podglady.append(image_preview(render_pdf_page(dokument, 0, PODGLAD), PODGLAD))
    return podglady


def _ogon(tekst: str) -> str:
    tekst = (tekst or "").strip()
    return tekst if len(tekst) <= MAX_WYJSCIA else "…" + tekst[-MAX_WYJSCIA:]


def _ogon_pliku(sciezka: Path) -> str:
    """Koniec dziennika programu — czytany od końca, bez wczytywania całości."""
    try:
        with sciezka.open("rb") as plik:
            plik.seek(0, os.SEEK_END)
            rozmiar = plik.tell()
            plik.seek(max(0, rozmiar - 4 * MAX_WYJSCIA))
            tekst = plik.read().decode("utf-8", errors="replace")
    except OSError:
        return ""
    return _ogon(tekst if rozmiar <= 4 * MAX_WYJSCIA else "…" + tekst)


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
    UruchomInput,
)
def run_program(ctx: ToolContext, args: UruchomInput) -> ToolResult:
    if not bwrap.dostepna():
        raise ToolError(
            "Programy serwera uruchamiam wyłącznie w piaskownicy, a ta nie działa na tym serwerze. "
            "Zgłoś to — do czasu naprawy tego nie zrobię."
        )
    polecenie = args.polecenie.strip()
    program = _program(polecenie)
    if ctx.opis_przed_uzyciem:
        _wymagaj_opisu(ctx, args, program)
    katalog = ctx.output_path("praca").parent / "praca"
    dom = katalog / ".dom"
    dom.mkdir(parents=True)
    _bez_acl(katalog)
    _bez_acl(dom)
    # ``rm`` serwera przenosi pliki do kosza /danaco/kosz, którego w piaskownicy nie ma — tu
    # katalog roboczy i tak znika po zadaniu, więc kasowanie ma być zwykłym kasowaniem.
    (dom / ".bin").mkdir()
    (dom / ".bin" / "rm").symlink_to(PRAWDZIWY_RM)
    # Programy pod nazwą zastępczą (program_catalog.ZASTEPCZE) — skrypt woła je tak jak w wykazie dziedziny.
    with contextlib.suppress(FileNotFoundError):
        for wpis in program_catalog.wpisy_katalogu():
            if wpis.get("prawdziwe"):
                (dom / ".bin" / wpis["polecenie"]).symlink_to(wpis["sciezka"])
    wejscie = _przygotuj(ctx, args, katalog)
    strona = _strona_do_katalogu(ctx, args.strona, katalog) if args.strona else None
    projekt = _projekt_konta(ctx, args.projekt, katalog) if args.projekt else None
    przed = _stan(katalog)

    bwrap_binary = bwrap.znajdz_bwrap()
    # Konto próbne bez trwałej pamięci budów: zależności w katalogu zadania.
    pamiec = None if ctx.gosc else bwrap.pamiec_budow(ctx.settings.cache_dir, ctx.owner_id)
    (dom / ".bazelrc").write_text(bwrap.bazelrc(pamiec), encoding="utf-8")
    dodatkowe = {
        **bwrap.srodowisko_programow(dom, pamiec=pamiec),
        "HOME": str(dom),
        # Krótki ``/tmp`` z piaskownicy: gniazda (Chromium, Xvfb) mają limit 108 bajtów ścieżki.
        "TMPDIR": "/tmp",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        # Piaskownica Chromium w Electronie wymaga uprawnień, których w bwrap nie ma.
        "ELECTRON_DISABLE_SANDBOX": "1",
        # Chrome z --no-sandbox, także wołany po nazwie (``.bin`` stoi pierwszy w PATH).
        **bwrap.nakladka_chrome(dom / ".bin"),
    }
    # Wspólny ekran serwera (Xvfb :99) jest poza piaskownicą i nie może być dzielony między
    # konta; program okienkowy dostaje własny ekran przez xvfb-run -a.
    for nazwa in ("DISPLAY", "XAUTHORITY"):
        dodatkowe.pop(nazwa, None)
    dodatkowe["PATH"] = f"{dom / '.bin'}:{_sciezka_programow()}"
    # Gradle bierze przekaźnik sieci z gradle.properties (network_proxy.WLASCIWOSCI_JAVY).
    bwrap.ustawienia_gradle(Path(dodatkowe["GRADLE_USER_HOME"]))
    # Zapis Fluttera (blokada, katalogi robocze wtyczki Gradle) do katalogu zadania — bez kopii programu.
    kopie = bwrap.zapis_sdk(dom)
    # Sieć tylko przez pośrednika: adresy publiczne na dozwolonych portach tak, usługi i adresy
    # serwera nie — tą samą drogą, którą idą proces CLI agenta i terminal modułu Kod.
    lacze = network_proxy.Lacze()
    wywolanie = bwrap.polecenie(
        bwrap_binary,
        [POWLOKA, "-c", PRZEKIERUJ, program, *args.argumenty],
        cwd=katalog,
        zapis=(katalog, *((pamiec,) if pamiec else ())),
        odczyt=(PAMIEC_PODRECZNA,),
        posrednik=lacze,
        srodowisko_procesu=bwrap.srodowisko(dodatkowe),
        pliki=kopie,
        katalogi_tylko_odczyt=((projekt, katalog / KATALOG_PROJEKTU),) if projekt else (),
    )
    ciezki = _ciezki(program, polecenie, *args.argumenty, *args.pliki_tekstowe.values())
    kolejka = ciezki_model(ctx, f"Program {polecenie}") if ciezki else contextlib.nullcontext()
    poczatek = time.monotonic()
    try:
        with kolejka, lacze:
            ctx.progress(f"Uruchamiam {polecenie}…")
            # Środowisko serwera MCP nie wchodzi nawet do procesu bwrap (w środku to ``/proc/1``).
            wynik = ctx.run_command(
                wywolanie,
                timeout=args.limit_s,
                cwd=katalog,
                env=bwrap.srodowisko_bwrap(),
                accepted_codes=WSZYSTKIE_KODY,
            )
    except ToolError as blad:
        # Komunikat nazywa program, a nie piaskownicę, w której działał.
        raise ToolError(str(blad).replace(bwrap_binary, polecenie)) from None
    finally:
        # Katalog łącza znika także wtedy, gdy kolejka ciężkich modeli nie wpuściła programu.
        lacze.zamknij()
    czas_s = round(time.monotonic() - poczatek, 1)

    wyjscie, bledy = _ogon_pliku(dom / "wyjscie.log"), _ogon_pliku(dom / "bledy.log")
    zmiany_strony = (
        _strona_z_katalogu(ctx, args.strona, katalog, strona, polecenie, wynik.returncode)
        if strona is not None
        else None
    )
    pliki = _wyniki(katalog, przed, args.zwroc)
    if wynik.returncode != 0 and not pliki and not (zmiany_strony and zmiany_strony["zapisane"]):
        tekst = bledy or wyjscie or _ogon(wynik.stderr) or "bez komunikatu"
        raise ToolError(f"{polecenie} zakończył się kodem {wynik.returncode}: {tekst[-1500:]}")
    if len(pliki) > MAX_WYNIKOW and not args.jako_zip:
        raise ToolError(
            f"Program zostawił {len(pliki)} plików. Zawęź wyniki polem zwroc albo ustaw jako_zip = true."
        )
    if sum(sciezka.stat().st_size for sciezka in pliki) > MAX_ROZMIAR_WYNIKOW:
        raise ToolError("Wyniki przekraczają 1,5 GB — zawęź je polem zwroc albo zmniejsz rozdzielczość.")

    # Obraz, wideo i dźwięk z programu generatywnego wracają ze znacznikiem pochodzenia IPTC
    # (AI Act, art. 50 ust. 2). Oznaczanie działa w tej samej piaskownicy co program.
    oznaczone: list[Path] = []
    if (
        pliki
        and not args.do_wgladu
        and provenance.generatywny(program, polecenie, *args.argumenty, *args.pliki_tekstowe.values())
    ):

        def w_piaskownicy(argumenty: list[str]) -> int:
            wywolanie_oznaczania = bwrap.polecenie(
                bwrap_binary,
                argumenty,
                cwd=katalog,
                zapis=(katalog,),
                srodowisko_procesu=bwrap.srodowisko(dodatkowe),
            )
            return ctx.run_command(
                wywolanie_oznaczania,
                timeout=OZNACZANIE_S,
                cwd=katalog,
                env=bwrap.srodowisko_bwrap(),
                accepted_codes=WSZYSTKIE_KODY,
            ).returncode

        ctx.progress("Oznaczam wyniki jako treść wygenerowaną przez AI…")
        oznaczone = provenance.oznacz(pliki, katalog, w_piaskownicy)

    uzyte: set[str] = set()
    if args.do_wgladu:
        # Pliki robocze agenta: ogląda je w podglądach, a do rozmowy nie trafiają.
        pliki_wynikowe = []
    elif args.jako_zip and pliki:
        archiwum = ctx.output_path(f"{bezpieczna_nazwa(polecenie, 'wyniki')}-wyniki.zip")
        with zipfile.ZipFile(archiwum, "w", compression=zipfile.ZIP_DEFLATED) as zip_:
            for sciezka in pliki:
                zip_.write(sciezka, str(sciezka.relative_to(katalog)))
        pliki_wynikowe = [OutputFile(archiwum, archiwum.name, f"Wyniki programu {polecenie}")]
    else:
        pliki_wynikowe = [
            OutputFile(sciezka, unique_name(sciezka.name, uzyte), f"Wynik programu {polecenie}")
            for sciezka in pliki
        ]
    return ToolResult(
        {
            "program": polecenie,
            "pliki_wejsciowe": wejscie,
            "kod_wyjscia": wynik.returncode,
            "czas_s": czas_s,
            "pliki": [plik.name for plik in pliki_wynikowe],
            # Wyniki z metadanymi „treść wygenerowana przez AI” (IPTC DigitalSourceType).
            **({"oznaczone_jako_ai": [plik.name for plik in oznaczone]} if oznaczone else {}),
            **({"do_wgladu": [str(p.relative_to(katalog)) for p in pliki]} if args.do_wgladu else {}),
            "wyjscie": wyjscie,
            "bledy": bledy or _ogon(wynik.stderr),
            **({"strona": zmiany_strony} if zmiany_strony is not None else {}),
        },
        f"{polecenie}: kod {wynik.returncode}, wyników: {len(pliki)}"
        + (f"; {_opis_zmian_strony(zmiany_strony)}" if zmiany_strony is not None else ""),
        images=_podglady(pliki),
        files=pliki_wynikowe,
    )


__all__ = ["program_instrukcja", "run_program", "server_programs"]
