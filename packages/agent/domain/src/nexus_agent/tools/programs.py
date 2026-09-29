"""Wszystkie programy serwera w rozmowie: spis i uruchamianie w piaskownicy.

Na serwerze stoi ponad 500 programów (``/danaco/programy``), a agent w rozmowie widział tylko
te, które miały własne narzędzie. Właściciel ustalił 27 września 2026, że Nexus ma mieć
do użycia wszystkie, a 28 września — że agent nie dostaje gotowców robiących pracę za model:
indeks programów ma w instrukcji (``nexus.agent.prompt``) i sam z nich korzysta tutaj.
Domykają to trzy narzędzia:

* ``server_programs`` — szczegóły z katalogu serwera: do czego służy program, kiedy go używać
  i przykład wywołania;
* ``program_instrukcja`` — pełna instrukcja programu (skill z ``katalog/skille``: ``SKILL.md``,
  a na żądanie plik z ``references/``), którą agent dociąga dopiero wtedy, gdy chce programu
  użyć — w instrukcji systemowej zajmowałaby setki tysięcy znaków;
* ``run_program`` — uruchomienie programu na kopiach plików użytkownika w piaskownicy z siecią
  tylko przez pośrednika, jak powłoka trybu Kod: widzi katalog roboczy, programy serwera
  i biblioteki systemu.

Granicy pilnuje piaskownica, nie indeks programów — ``bash`` i ``python`` też są programami
serwera, więc wykaz odmów (``programy_serwera.NIEURUCHAMIALNE``) zatrzymuje tylko to, co
w piaskownicy nie ma sensu (usługi w tle, programy wyłącznie okienkowe). Katalog domowy
programu jest ukrytym podkatalogiem katalogu roboczego: wspólny dla kont zbierałby profile,
historie i wykazy ostatnich plików jednego klienta i pokazywał je następnemu.

Wyniki zbiera proces roboczy, już poza piaskownicą, więc bierze wyłącznie zwykłe pliki:
dowiązanie symboliczne utworzone przez program wskazywałoby na pliki serwera widziane
stąd, a nie z piaskownicy.

Narzędzie może uruchomić modele o licencji niekomercyjnej (m.in. XTTS-v2, F5-TTS, InsightFace),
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
import shutil
import stat
import time
import unicodedata
import zipfile
from pathlib import Path
from typing import Any, Literal

import pymupdf
from PIL import Image
from pydantic import Field

from nexus import pochodzenie, programy_serwera
from nexus.agent import piaskownica, posrednik_sieci
from nexus.agent.przestrzenie import projekt_konta
from nexus.sciezki_programow import sciezka_programu
from nexus.tools.base import (
    OutputFile,
    ToolContext,
    ToolError,
    ToolInput,
    ToolResult,
    image_preview,
    registry,
)
from nexus.tools.common import bezpieczna_nazwa, ciezki_model, render_pdf_page, unique_name
from nexus.tworczy.strony import SiteError, site_store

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
    # (serwer zdjął uruchamiacze python-*, moss-tts, comfyui, rife, rvm, wav2lip 28.09.2026).
    "comfyui",
    "moss_tts",
    "practical-rife",
    "robustvideomatting",
    "wav2lip",
)
#: Środowiska Pythona z ciężkimi modelami: nazwy z indeksu (``python (lektor-xtts)``) i ze starego
#: układu (``/danaco/programy/srodowiska/<nazwa>/bin/python``).
SRODOWISKA_CIEZKIE = (
    "awatar-", "lektor-", "muzyka-", "glos", "ocena", "3d", "obrazy", "stable-audio", "twarze", "wideo",
)  # fmt: skip
#: Te same środowiska w układzie według dziedzin (ns341156): katalog środowiska pod /danaco/programy.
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
#: Przekaźnik pośrednika sieci startuje wcześniej — w poleceniu z ``posrednik_sieci.Lacze``.
POWLOKA = "/usr/bin/bash"
PRZEKIERUJ = 'exec "$0" "$@" >"$HOME/wyjscie.log" 2>"$HOME/bledy.log"'
#: Środowisko systemu: pełny PATH i położenia SDK (Rust, Java, Go, przeglądarki, modele).
#: Proces roboczy ma krótszy PATH, więc skrypt nie znajdował po nazwie m.in. pythona,
#: javy, blendera i narzędzi Rusta, a ``rustup`` bez ``RUSTUP_HOME`` nie wybierał wersji.
SRODOWISKO_SYSTEMU = Path("/etc/environment")
#: Zmienne wskazujące katalogi, do których program pisze; ``/danaco/programy`` jest w piaskownicy
#: tylko do odczytu, więc idą do katalogu domowego uruchomienia.
DO_ZAPISU = {
    "CARGO_HOME": ".cargo",
    "UV_CACHE_DIR": ".cache/uv",
    "BUN_INSTALL": ".bun",
    "BUN_INSTALL_CACHE_DIR": ".bun/install/cache",
    "BUN_RUNTIME_TRANSPILER_CACHE_PATH": ".bun/transpiler",
    "DENO_DIR": ".cache/deno",
    "DENO_INSTALL_ROOT": ".deno",
    "GRADLE_USER_HOME": ".gradle",
    "PNPM_CONFIG_CACHE_DIR": ".cache/pnpm",
}
#: Pamięci podręczne serwera (modele, moduły Go) — do odczytu.
PAMIEC_PODRECZNA = Path("/danaco/cache")
#: Flutter przy każdym starcie otwiera do zapisu blokadę we własnym ``bin/cache``; dostaje
#: własną kopię pliku z katalogu uruchomienia (reszta SDK zostaje tylko do odczytu).
BLOKADA_FLUTTERA = sciezka_programu("flutter", "bin", "cache", "lockfile")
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


def _opis_wpisu(wpis: dict[str, Any], instrukcje: programy_serwera.Skille | None = None) -> dict[str, Any]:
    polecenie = wpis["polecenie"]
    opis = {
        "polecenie": polecenie,
        "dzial": programy_serwera.NAZWY_DZIALOW.get(wpis["kategoria"], wpis["kategoria"]),
        "do_czego": wpis.get("do_czego", ""),
        "kiedy_uzywac": wpis.get("kiedy_uzywac") or [],
        "dostep": programy_serwera.dostep(polecenie),
    }
    if wpis.get("kiedy_NIE_uzywac"):
        opis["kiedy_nie"] = wpis["kiedy_NIE_uzywac"]
    opis["przyklad"] = wpis.get("wywolanie") or f"{polecenie} --help (sposób użycia)"
    if instrukcje is not None and (id_ := instrukcje.id_programu(polecenie)):
        opis["instrukcja"] = f"program_instrukcja(nazwa='{id_}')"
    return opis


# --- spis ----------------------------------------------------------------------------------------


class SpisInput(ToolInput):
    szukaj: str = Field(
        "",
        max_length=120,
        description="Nazwa programu albo zadanie, np. 'nuty', 'midi', 'raw', 'hdr', 'pdf', '3d', 'cad', "
        "'napisy'. Puste — przegląd działów.",
    )
    dzial: Literal[
        "", "kod", "web", "tresci", "grafika", "testy", "bezpieczenstwo", "dane", "devops", "inne"
    ] = Field("", description="Zawężenie do działu katalogu; grafika obejmuje też dźwięk, wideo i 3D.")
    limit: int = Field(25, ge=1, le=80, description="Ile pozycji zwrócić.")


@registry.register(
    "server_programs",
    """Spis programów serwera — ponad 500 pozycji: grafika i zdjęcia, dźwięk i muzyka, nuty
i MIDI, wideo, 3D i CAD, dokumenty, druk, OCR, dane, kod. Dla każdego programu podaje, do czego
służy, kiedy go używać i przykład wywołania. Indeks masz w instrukcji; tu sprawdzasz szczegóły
programu albo szukasz po zadaniu, zanim powiesz użytkownikowi, że czegoś nie umiesz.""",
    SpisInput,
)
def server_programs(ctx: ToolContext, args: SpisInput) -> ToolResult:
    try:
        wpisy = programy_serwera.wpisy_katalogu()
    except FileNotFoundError as blad:
        raise ToolError("Katalog programów serwera jest niedostępny.") from blad
    if args.dzial:
        wpisy = [wpis for wpis in wpisy if wpis["kategoria"] == args.dzial]
    fraza = _bez_ogonkow(args.szukaj.strip())
    if not fraza:
        dzialy: dict[str, list[str]] = {}
        for wpis in wpisy:
            dzialy.setdefault(wpis["kategoria"], []).append(wpis["polecenie"])
        przeglad = {
            programy_serwera.NAZWY_DZIALOW.get(kategoria, kategoria): {
                "programow": len(polecenia),
                "przyklady": sorted(polecenia, key=str.lower)[:15],
            }
            for kategoria, polecenia in sorted(dzialy.items())
        }
        return ToolResult(
            {"programow": len(wpisy), "dzialy": przeglad, "wskazowka": "Zawęź polem szukaj albo dzial."},
            f"Programy serwera: {len(wpisy)}",
        )

    rdzenie = [_rdzen(slowo) for slowo in re.split(r"[\s,;]+", fraza) if slowo]
    trafienia: list[tuple[int, dict[str, Any]]] = []
    for wpis in wpisy:
        nazwa = _bez_ogonkow(wpis["polecenie"])
        tresc = _bez_ogonkow(
            " ".join(
                [
                    wpis.get("do_czego", ""),
                    " ".join(wpis.get("kiedy_uzywac") or []),
                    wpis.get("wywolanie") or "",
                ]
            )
        )
        punkty = 10 * (nazwa == fraza) + sum(3 * (rdzen in nazwa) + (rdzen in tresc) for rdzen in rdzenie)
        if punkty:
            trafienia.append((punkty, wpis))
    trafienia.sort(key=lambda para: (-para[0], para[1]["polecenie"].lower()))
    instrukcje = programy_serwera.skille()
    wynik = [_opis_wpisu(wpis, instrukcje) for _punkty, wpis in trafienia[: args.limit]]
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
        description="Nazwa programu z indeksu (np. magick, darktable-cli, python (dzwiek)) albo id "
        "instrukcji ze znacznika [s:id] (np. postgresql).",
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


def _ukryte_instrukcje(instrukcje: programy_serwera.Skille) -> set[str]:
    """Id instrukcji programów ukrytych przed agentem (silnik agenta, kosz, serwer poczty)."""
    return {programy_serwera.klucz_polecenia(nazwa) for nazwa in programy_serwera.UKRYTE} | instrukcje.ukryte


def _widoczne_polecenia(instrukcje: programy_serwera.Skille) -> list[str]:
    """Polecenia z instrukcją, które wolno podpowiedzieć — bez wskazujących instrukcję ukrytą."""
    ukryte = _ukryte_instrukcje(instrukcje)
    return sorted(
        klucz for klucz, id_ in instrukcje.polecenia.items() if klucz not in ukryte and id_ not in ukryte
    )


def _katalog_instrukcji(instrukcje: programy_serwera.Skille, nazwa: str) -> tuple[str, Path]:
    """Id i katalog skilla dla nazwy programu albo id; nazwa nigdy nie staje się ścieżką wprost."""
    nazwa = nazwa.strip()
    if "\x00" in nazwa:
        raise ToolError("Nazwa programu nie może zawierać znaku NUL.")
    id_ = instrukcje.id_programu(nazwa)
    if not id_ and programy_serwera.NAZWA_SKILLA.match(nazwa) and ".." not in nazwa:
        id_ = nazwa if (instrukcje.katalog / nazwa / "SKILL.md").is_file() else ""
    if not id_ or id_ in _ukryte_instrukcje(instrukcje):
        podobne = difflib.get_close_matches(
            programy_serwera.klucz_polecenia(nazwa), _widoczne_polecenia(instrukcje), n=5
        )
        raise ToolError(
            f"Nie ma instrukcji programu „{nazwa}”."
            + (f" Podobne: {', '.join(podobne)}." if podobne else "")
            + " Program bez znacznika [s] w indeksie opisuje server_programs, a jego opcje — `--help`."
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


@registry.register(
    "program_instrukcja",
    """Pełna instrukcja programu serwera: jak go wywołać na tym serwerze, gotowe przepisy krok po kroku,
ustawienia jakości, pułapki i sprawdzanie wyniku. Pobierz ją, zanim użyjesz programu ze znacznikiem [s]
w indeksie (nazwa programu albo id ze znacznika [s:id]). Pole `dodatkowe` wymienia dłuższe materiały
(references/…), które czytasz polem plik; skrypty pomocnicze z pola `skrypty` uruchamiasz przez
run_program pełną ścieżką.""",
    InstrukcjaInput,
)
def program_instrukcja(ctx: ToolContext, args: InstrukcjaInput) -> ToolResult:
    instrukcje = programy_serwera.skille()
    if instrukcje is None:
        raise ToolError(
            "Instrukcji programów nie ma jeszcze na tym serwerze. Opis i przykład wywołania programu podaje "
            "server_programs, a wszystkie opcje — sam program (`--help`)."
        )
    id_, katalog = _katalog_instrukcji(instrukcje, args.nazwa)
    sciezka = _plik_instrukcji(katalog, id_, args.plik)
    tresc = sciezka.read_text(encoding="utf-8", errors="replace")
    fragment = tresc[args.od : args.od + MAX_INSTRUKCJI]
    plik = sciezka.relative_to(katalog.resolve()).as_posix()
    dane: dict[str, Any] = {
        "instrukcja": id_,
        "plik": plik,
        "znakow": len(tresc),
        "tresc": fragment,
        "dodatkowe": _pliki_skilla(katalog, "*.md"),
        "skrypty": [f"{katalog}/{nazwa}" for nazwa in _pliki_skilla(katalog, "scripts/*")],
    }
    if args.od + MAX_INSTRUKCJI < len(tresc):
        dane["ucieto"] = f"dalszy ciąg: program_instrukcja z od = {args.od + MAX_INSTRUKCJI}"
    return ToolResult(dane, f"Instrukcja programu {id_}: {plik}")


# --- uruchomienie ----------------------------------------------------------------------------------


class UruchomInput(ToolInput):
    polecenie: str = Field(
        min_length=1,
        max_length=200,
        description="Nazwa programu ze spisu (server_programs), np. lilypond, darktable-cli, openscad, "
        "bash, środowisko Pythona z indeksu, np. python (dzwiek), albo pełna ścieżka, np. "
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
    powod = programy_serwera.uruchamialny(os.path.basename(polecenie))
    if powod:
        raise ToolError(f"{polecenie}: {powod}.")
    if "/" in polecenie:
        # Środowiska Pythona i skrypty programów nie mają własnej nazwy w PATH
        # (np. /danaco/programy/dzwiek/python-dzwiek/srodowisko/bin/python).
        sciezka = os.path.normpath(polecenie)
        if not sciezka.startswith(KATALOGI_PROGRAMOW):
            raise ToolError("Program podany ścieżką musi leżeć w /danaco/programy albo /usr/bin.")
        if not (os.path.isfile(sciezka) and os.access(sciezka, os.X_OK)):
            raise ToolError(f"Nie ma programu {sciezka} — sprawdź ścieżkę w indeksie programów.")
        if programy_serwera.usluga_nexusa(sciezka):
            raise ToolError(f"{polecenie}: program niedostępny.")
        return sciezka
    if polecenie.startswith("."):
        raise ToolError("Podaj nazwę programu ze spisu serwera albo pełną ścieżkę.")
    with contextlib.suppress(FileNotFoundError):
        for wpis in programy_serwera.wpisy_katalogu():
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
    if programy_serwera.usluga_nexusa(sciezka):
        raise ToolError(f"{polecenie}: program niedostępny.")
    return sciezka


def _srodowisko_systemu() -> dict[str, str]:
    """Zmienne z ``/etc/environment`` bez niczego, co wygląda na sekret."""
    zmienne: dict[str, str] = {}
    try:
        wiersze = SRODOWISKO_SYSTEMU.read_text(encoding="utf-8").splitlines()
    except OSError:
        return zmienne
    for wiersz in wiersze:
        nazwa, znak, wartosc = wiersz.strip().removeprefix("export ").partition("=")
        nazwa = nazwa.strip()
        if not znak or not re.fullmatch(r"[A-Z_][A-Z0-9_]*", nazwa):
            continue
        if re.search(r"TOKEN|KEY|SECRET|PASS", nazwa):
            continue
        zmienne[nazwa] = wartosc.strip().strip("\"'")
    return zmienne


def _sciezka_programow() -> str:
    """PATH, w którym szuka się programów: systemowy, a bez niego — procesu roboczego."""
    return _srodowisko_systemu().get("PATH") or piaskownica.srodowisko()["PATH"]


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
        # (próba na przedsionku 28.09.2026: 87 plików). Zmiany wracają tylko po pracy bez błędu.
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
środowisko python (dzwiek)), PDF (mutool, pdfcpu, gs), skład (typst,
weasyprint) i dane (python, jq, sqlite3).
Działa w piaskownicy jak powłoka, z internetem przez pośrednika: adresy publiczne tak, usługi serwera
i sieci prywatne nie (przeglądarce podaj --proxy-server=http://127.0.0.1:3128). Pliki użytkownika
(file_id) lądują w katalogu roboczym pod nazwami z listy załączników, pliki źródłowe piszesz polem
pliki_tekstowe, a nowe pliki z katalogu roboczego wracają jako wyniki. Kilka programów po kolei złożysz
skryptem bash; program okienkowy uruchom przez xvfb-run -a (Krita i Scribus: xvfb-run -a env
QT_QPA_PLATFORM=xcb …; MuseScore bez ekranu: QT_QPA_PLATFORM=offscreen MU_QT_QPA_PLATFORM=offscreen); usługę
(postgres, qdrant, valkey-server) uruchom w tle w tym samym skrypcie i zatrzymaj przed końcem; opcje
sprawdzisz przez --help. Nazwę i przykład wywołania podaje server_programs, a pełną instrukcję programu
— program_instrukcja.""",
    UruchomInput,
)
def run_program(ctx: ToolContext, args: UruchomInput) -> ToolResult:
    if not piaskownica.dostepna():
        raise ToolError(
            "Programy serwera uruchamiam wyłącznie w piaskownicy, a ta nie działa na tym serwerze. "
            "Zgłoś to — do czasu naprawy tego nie zrobię."
        )
    polecenie = args.polecenie.strip()
    program = _program(polecenie)
    katalog = ctx.output_path("praca").parent / "praca"
    dom = katalog / ".dom"
    dom.mkdir(parents=True)
    _bez_acl(katalog)
    _bez_acl(dom)
    # ``rm`` serwera przenosi pliki do kosza /danaco/kosz, którego w piaskownicy nie ma — tu
    # katalog roboczy i tak znika po zadaniu, więc kasowanie ma być zwykłym kasowaniem.
    (dom / ".bin").mkdir()
    (dom / ".bin" / "rm").symlink_to(PRAWDZIWY_RM)
    # Programy pod nazwą zastępczą (programy_serwera.ZASTEPCZE) — skrypt woła je tak jak w indeksie.
    with contextlib.suppress(FileNotFoundError):
        for wpis in programy_serwera.wpisy_katalogu():
            if wpis.get("prawdziwe"):
                (dom / ".bin" / wpis["polecenie"]).symlink_to(wpis["sciezka"])
    wejscie = _przygotuj(ctx, args, katalog)
    strona = _strona_do_katalogu(ctx, args.strona, katalog) if args.strona else None
    projekt = _projekt_konta(ctx, args.projekt, katalog) if args.projekt else None
    przed = _stan(katalog)

    bwrap = piaskownica.znajdz_bwrap()
    system = _srodowisko_systemu()
    dodatkowe = {
        **system,
        "HOME": str(dom),
        # Krótki ``/tmp`` z piaskownicy: gniazda (Chromium, Xvfb) mają limit 108 bajtów ścieżki.
        "TMPDIR": "/tmp",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        # Piaskownica Chromium w Electronie wymaga uprawnień, których w bwrap nie ma.
        "ELECTRON_DISABLE_SANDBOX": "1",
        "PUB_CACHE": str(dom / ".pub-cache"),
    }
    for nazwa, podkatalog in DO_ZAPISU.items():
        if nazwa in system:
            dodatkowe[nazwa] = str(dom / podkatalog)
    # Pamięci podręczne bibliotek (numba w librosie, matplotlib) — do zapisu tylko u siebie.
    dodatkowe["NUMBA_CACHE_DIR"] = str(dom / ".cache" / "numba")
    dodatkowe["MPLCONFIGDIR"] = str(dom / ".cache" / "matplotlib")
    # Wspólny ekran serwera (Xvfb :99) jest poza piaskownicą i nie może być dzielony między
    # konta; program okienkowy dostaje własny ekran przez xvfb-run -a.
    for nazwa in ("DISPLAY", "XAUTHORITY"):
        dodatkowe.pop(nazwa, None)
    dodatkowe["PATH"] = f"{dom / '.bin'}:{_sciezka_programow()}"
    blokada_fluttera = dom / "flutter.lockfile"
    blokada_fluttera.touch()
    # Sieć tylko przez pośrednika: adresy publiczne na dozwolonych portach tak, usługi i adresy
    # serwera nie — tą samą drogą, którą idą proces CLI agenta i terminal modułu Kod.
    lacze = posrednik_sieci.Lacze()
    wywolanie = piaskownica.polecenie(
        bwrap,
        [POWLOKA, "-c", PRZEKIERUJ, program, *args.argumenty],
        cwd=katalog,
        zapis=(katalog,),
        odczyt=(PAMIEC_PODRECZNA,),
        posrednik=lacze,
        srodowisko_procesu=piaskownica.srodowisko(dodatkowe),
        pliki=((blokada_fluttera, BLOKADA_FLUTTERA),),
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
                env=piaskownica.srodowisko_bwrap(),
                accepted_codes=WSZYSTKIE_KODY,
            )
    except ToolError as blad:
        # Komunikat nazywa program, a nie piaskownicę, w której działał.
        raise ToolError(str(blad).replace(bwrap, polecenie)) from None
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
    if pliki and not args.do_wgladu and pochodzenie.generatywny(
        program, polecenie, *args.argumenty, *args.pliki_tekstowe.values()
    ):

        def w_piaskownicy(argumenty: list[str]) -> int:
            wywolanie_oznaczania = piaskownica.polecenie(
                bwrap,
                argumenty,
                cwd=katalog,
                zapis=(katalog,),
                srodowisko_procesu=piaskownica.srodowisko(dodatkowe),
            )
            return ctx.run_command(
                wywolanie_oznaczania,
                timeout=OZNACZANIE_S,
                cwd=katalog,
                env=piaskownica.srodowisko_bwrap(),
                accepted_codes=WSZYSTKIE_KODY,
            ).returncode

        ctx.progress("Oznaczam wyniki jako treść wygenerowaną przez AI…")
        oznaczone = pochodzenie.oznacz(pliki, katalog, w_piaskownicy)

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
