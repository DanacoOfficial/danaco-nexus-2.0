"""Wszystkie programy serwera w rozmowie: spis i uruchamianie w piaskownicy.

Na serwerze stoi ponad 500 programów (``/danaco/programy``), a agent w rozmowie widział tylko
te, które miały własne narzędzie. Właściciel ustalił 27 września 2026, że Nexus ma mieć
do użycia wszystkie. Domykają to dwa narzędzia:

* ``server_programs`` — spis z katalogu serwera: do czego służy program, kiedy go używać,
  przykład wywołania i droga do niego (narzędzie dedykowane albo ``run_program``);
* ``run_program`` — uruchomienie programu na kopiach plików użytkownika w piaskownicy bez
  sieci, jak powłoka trybu Kod: widzi katalog roboczy, programy serwera i biblioteki systemu.

Granicy pilnuje piaskownica, nie wykaz programów — ``bash`` i ``python`` też są programami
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
import fnmatch
import os
import re
import shutil
import stat
import tempfile
import time
import unicodedata
import zipfile
from pathlib import Path
from typing import Any, Literal

import pymupdf
from PIL import Image
from pydantic import Field

from nexus import programy_serwera
from nexus.agent import piaskownica, posrednik_sieci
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

#: Programy liczące ciężkimi modelami: idą przez kolejkę jednego modelu naraz.
CIEZKIE = (
    "python-awatar-",
    "python-lektor-",
    "python-muzyka-",
    "python-glos-",
    "python-ocena",
    "python-3d",
    "sd-cpp",
    "audiocpp-",
    "acestep-",
    "danaco-obraz",
    "danaco-muzyka",
    "danaco-lektor",
    "danaco-transkrypcja",
    "danaco-rozdziel-audio",
    "whisperx",
    "demucs",
    "blender",
    "colmap",
    "DensifyPointCloud",
    "llama-",
    "diffusers-cli",
    "realesrgan",
    "comfyui",
)
#: Wszystkie kody wyjścia wracają do modelu: wiele programów kończy się kodem różnym od zera
#: przy samych ostrzeżeniach. Błędem jest dopiero brak wyniku, sygnał albo limit czasu.
WSZYSTKIE_KODY = tuple(range(256))
MAX_WYNIKOW = 40
MAX_ROZMIAR_WYNIKOW = 1536 * 1024 * 1024
MAX_TEKSTOW = 200_000
MAX_WYJSCIA = 6000
#: Wyjście programu idzie do plików w ukrytym katalogu domowym, a nie do potoku: potok
#: trzymałby całe wyjście w pamięci procesu roboczego (``cat`` dużego pliku, ``yes``).
POWLOKA = "/usr/bin/bash"
#: Przed programem startuje przekaźnik pośrednika sieci (``127.0.0.1:3128`` w piaskownicy);
#: program rusza dopiero, gdy przekaźnik słucha.
PRZEKIERUJ = (
    '/usr/bin/python3 "$HOME/przekaznik.py" "$POSREDNIK_GNIAZDO" 3128 >/dev/null 2>&1 & '
    "for _ in $(seq 100); do (exec 3<>/dev/tcp/127.0.0.1/3128) 2>/dev/null && break; sleep 0.05; done; "
    'exec "$0" "$@" >"$HOME/wyjscie.log" 2>"$HOME/bledy.log"'
)
POSREDNIK = f"http://127.0.0.1:{posrednik_sieci.PORT}"
#: Gniazdo pośrednika w krótkim katalogu: ścieżka gniazda uniksowego ma limit 108 bajtów,
#: a katalog zadania leży głęboko.
KATALOG_GNIAZD_SIECI = Path(tempfile.gettempdir()) / "nexus-siec"
#: Środowisko systemu: pełny PATH i położenia SDK (Rust, Java, Go, przeglądarki, modele).
#: Proces roboczy ma krótszy PATH, więc skrypt nie znajdował po nazwie m.in. pythona,
#: javy, blendera i narzędzi Rusta, a ``rustup`` bez ``RUSTUP_HOME`` nie wybierał wersji.
SRODOWISKO_SYSTEMU = Path("/etc/environment")
#: Zmienne wskazujące katalogi, do których program pisze; ``/danaco/programy`` jest w piaskownicy
#: tylko do odczytu, więc idą do katalogu domowego uruchomienia.
DO_ZAPISU = {"CARGO_HOME": ".cargo", "UV_CACHE_DIR": ".cache/uv"}
#: Pamięci podręczne serwera (modele, moduły Go) — do odczytu.
PAMIEC_PODRECZNA = Path("/danaco/cache")
#: Flutter przy każdym starcie otwiera do zapisu blokadę we własnym ``bin/cache``; dostaje
#: własną kopię pliku z katalogu uruchomienia (reszta SDK zostaje tylko do odczytu).
BLOKADA_FLUTTERA = Path("/danaco/programy/flutter/bin/cache/lockfile")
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


def _opis_wpisu(wpis: dict[str, Any]) -> dict[str, Any]:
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
służy, kiedy go używać, przykład wywołania i drogę dostępu: narzędzie dedykowane albo
run_program. Sprawdzaj go, zanim powiesz użytkownikowi, że czegoś nie umiesz.""",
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
    wynik = [_opis_wpisu(wpis) for _punkty, wpis in trafienia[: args.limit]]
    return ToolResult(
        {"szukaj": args.szukaj, "znalezione": len(trafienia), "programy": wynik},
        f"Programy serwera: „{args.szukaj}” — {len(trafienia)} pozycji",
    )


# --- uruchomienie ----------------------------------------------------------------------------------


class UruchomInput(ToolInput):
    polecenie: str = Field(
        min_length=1,
        max_length=80,
        description="Nazwa programu ze spisu (server_programs), np. lilypond, darktable-cli, openscad, "
        "python-dzwiek, bash.",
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


def _program(polecenie: str) -> str:
    """Ścieżka programu serwera o tej nazwie albo błąd z podpowiedzią dla modelu."""
    powod = programy_serwera.uruchamialny(polecenie)
    if powod:
        raise ToolError(f"{polecenie}: {powod}.")
    if "/" in polecenie or polecenie.startswith("."):
        raise ToolError("Podaj nazwę programu ze spisu serwera, nie ścieżkę.")
    with contextlib.suppress(FileNotFoundError):
        for wpis in programy_serwera.wpisy_katalogu():
            if wpis["polecenie"] == polecenie and os.path.isfile(wpis["sciezka"]):
                if os.access(wpis["sciezka"], os.X_OK):
                    return str(wpis["sciezka"])
    sciezka = shutil.which(polecenie, path=_sciezka_programow())
    if not sciezka:
        raise ToolError(f"Nie ma programu „{polecenie}” — sprawdź nazwę w server_programs.")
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


def _ciezki(polecenie: str) -> bool:
    return polecenie.startswith(CIEZKIE)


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
    """Pliki nowe i zmienione przez program, zawężone wzorcami."""
    wyniki = []
    for sciezka in _zwykle_pliki(katalog):
        wzgledna = str(sciezka.relative_to(katalog))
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
python-dzwiek), PDF (mutool, pdfcpu, gs), skład (typst, weasyprint) i dane (python, jq, sqlite3).
Działa w piaskownicy jak powłoka, z internetem przez pośrednika: adresy publiczne tak, usługi serwera
i sieci prywatne nie (przeglądarce podaj --proxy-server=http://127.0.0.1:3128). Pliki użytkownika
(file_id) lądują w katalogu roboczym pod nazwami z listy załączników, pliki źródłowe piszesz polem
pliki_tekstowe, a nowe pliki z katalogu roboczego wracają jako wyniki. Kilka programów po kolei złożysz
skryptem bash; program okienkowy uruchom przez xvfb-run -a (Krita i Scribus robią to same); usługę
(postgres, qdrant, valkey-server) uruchom w tle w tym samym skrypcie i zatrzymaj przed końcem; opcje
sprawdzisz przez --help. Nazwę i przykład wywołania podaje server_programs. Gdy zadanie ma narzędzie
dedykowane, użyj najpierw jego.""",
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
    wejscie = _przygotuj(ctx, args, katalog)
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
        # Sieć tylko przez pośrednika: adresy publiczne tak, usługi serwera nie.
        **dict.fromkeys(("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"), POSREDNIK),
        **dict.fromkeys(("NO_PROXY", "no_proxy"), "localhost,127.0.0.1,::1"),
        "NODE_USE_ENV_PROXY": "1",
    }
    for nazwa, podkatalog in DO_ZAPISU.items():
        if nazwa in system:
            dodatkowe[nazwa] = str(dom / podkatalog)
    blokada_fluttera = dom / "flutter.lockfile"
    blokada_fluttera.touch()
    (dom / "przekaznik.py").write_text(posrednik_sieci.PRZEKAZNIK, encoding="utf-8")
    KATALOG_GNIAZD_SIECI.mkdir(parents=True, exist_ok=True, mode=0o700)
    katalog_gniazda = Path(tempfile.mkdtemp(dir=KATALOG_GNIAZD_SIECI))
    gniazdo = katalog_gniazda / "s.sock"
    dodatkowe["POSREDNIK_GNIAZDO"] = str(gniazdo)
    wywolanie = piaskownica.polecenie(
        bwrap,
        [POWLOKA, "-c", PRZEKIERUJ, program, *args.argumenty],
        cwd=katalog,
        zapis=(katalog, katalog_gniazda),
        odczyt=(PAMIEC_PODRECZNA,),
        siec=False,
        srodowisko_procesu=piaskownica.srodowisko(dodatkowe),
        pliki=((blokada_fluttera, BLOKADA_FLUTTERA),),
    )
    kolejka = ciezki_model(ctx, f"Program {polecenie}") if _ciezki(polecenie) else contextlib.nullcontext()
    poczatek = time.monotonic()
    try:
        with kolejka, posrednik_sieci.PosrednikSieci(gniazdo):
            ctx.progress(f"Uruchamiam {polecenie}…")
            wynik = ctx.run_command(
                wywolanie, timeout=args.limit_s, cwd=katalog, accepted_codes=WSZYSTKIE_KODY
            )
    except ToolError as blad:
        # Komunikat nazywa program, a nie piaskownicę, w której działał.
        raise ToolError(str(blad).replace(bwrap, polecenie)) from None
    finally:
        shutil.rmtree(katalog_gniazda, ignore_errors=True)
    czas_s = round(time.monotonic() - poczatek, 1)

    wyjscie, bledy = _ogon_pliku(dom / "wyjscie.log"), _ogon_pliku(dom / "bledy.log")
    pliki = _wyniki(katalog, przed, args.zwroc)
    if wynik.returncode != 0 and not pliki:
        tekst = bledy or wyjscie or _ogon(wynik.stderr) or "bez komunikatu"
        raise ToolError(f"{polecenie} zakończył się kodem {wynik.returncode}: {tekst[-1500:]}")
    if len(pliki) > MAX_WYNIKOW and not args.jako_zip:
        raise ToolError(
            f"Program zostawił {len(pliki)} plików. Zawęź wyniki polem zwroc albo ustaw jako_zip = true."
        )
    if sum(sciezka.stat().st_size for sciezka in pliki) > MAX_ROZMIAR_WYNIKOW:
        raise ToolError("Wyniki przekraczają 1,5 GB — zawęź je polem zwroc albo zmniejsz rozdzielczość.")

    uzyte: set[str] = set()
    if args.jako_zip and pliki:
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
            "wyjscie": wyjscie,
            "bledy": bledy or _ogon(wynik.stderr),
        },
        f"{polecenie}: kod {wynik.returncode}, wyników: {len(pliki)}",
        images=_podglady(pliki),
        files=pliki_wynikowe,
    )


__all__ = ["run_program", "server_programs"]
