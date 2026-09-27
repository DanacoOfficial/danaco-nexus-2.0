"""Programy serwera a agent: katalog ``/danaco/programy``, droga do każdego programu i przegląd.

Na serwerze stoi ponad 500 programów, a agent w rozmowie widział tylko te, które miały własne
narzędzie w ``nexus.tools`` — reszta była dla niego niewidoczna. 27 września 2026 wyszło to
w praktyce: model odpowiadał, że nie umie tworzyć muzyki, choć kompozytor stał na serwerze
od trzech dni. Tego samego dnia właściciel ustalił, że Nexus ma mieć do użycia wszystkie
programy serwera: dedykowane narzędzia dla najważniejszych (``NARZEDZIA_DEDYKOWANE``),
a dla reszty ``server_programs`` (spis) i ``run_program`` (uruchomienie w piaskownicy).

Moduł czyta katalog serwera (``katalog/rejestr/*.json``) i mówi, jak agent dociera do każdego
programu. Trzyma też stan przeglądu: które programy ktoś rozpatrzył, czy zasługują na
narzędzie dedykowane albo wzmiankę w instrukcji agenta (``docs/LUKA-NARZEDZI.md``). Nowy
program jest dostępny od razu przez ``run_program``; diagnostyka i bramka budowy wypisują
nierozpatrzone, żeby o nim wiedział też człowiek. Programy z kategorii ``TYLKO_TRYB_KOD``
służą budowie oprogramowania i przeglądu nie wymagają.

Po rozpatrzeniu nowych pozycji: ``python -m nexus.programy_serwera --zapisz``.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

REJESTR = Path(os.environ.get("NEXUS_REJESTR_PROGRAMOW", "/danaco/programy/katalog/rejestr"))
PRZEJRZANE = Path(__file__).with_name("programy_przejrzane.json")
TYLKO_TRYB_KOD = frozenset({"kod", "devops", "bezpieczenstwo", "testy"})
NAZWY_DZIALOW = {
    "kod": "kod i języki",
    "web": "strony i aplikacje",
    "tresci": "treści i język",
    "grafika": "grafika, dźwięk, wideo, 3D",
    "testy": "testy i przeglądarki",
    "bezpieczenstwo": "bezpieczeństwo",
    "dane": "dane i dokumenty",
    "devops": "system",
    "inne": "inne",
}

#: Programy, za którymi stoi narzędzie dedykowane — ma ustawienia zawodowe, kontrolę
#: licencji i oznaczenie treści AI, więc ma pierwszeństwo przed ``run_program``.
NARZEDZIA_DEDYKOWANE: dict[str, str] = {
    "auto-editor": "cut_silence",
    "d2": "render_diagram",
    "danaco-druk": "print_ready_pdf",
    "danaco-dokument-na-tekst": "analyze_document_structure",
    "danaco-glebia": "depth_map",
    "danaco-koloryzacja": "colorize_photo",
    "danaco-lektor": "voice_over",
    "danaco-lottie": "render_lottie",
    "danaco-mastering": "master_audio",
    "danaco-muzyka": "generate_music",
    "danaco-obraz": "generate_image",
    "danaco-odszum": "clean_audio",
    "danaco-ozyw-zdjecie": "animate_photo",
    "danaco-retusz-twarzy": "restore_faces",
    "danaco-rozdziel-audio": "split_audio_tracks",
    "danaco-transkrypcja": "transcribe_speakers",
    "danaco-twarze-indeks": "find_faces",
    "danaco-usun-obiekt": "inpaint_photo",
    "docling": "analyze_document_structure",
    "ffmpeg": "media_process",
    "gifski": "video_to_gif",
    "gitleaks": "code_check",
    "inkscape": "design_vector",
    "jscpd": "code_check",
    "languagetool": "check_grammar",
    "libreoffice": "convert_documents",
    "lighthouse": "web_audit",
    "manim": "animate_explainer",
    "mmdc": "render_diagram",
    "osv-scanner": "code_check",
    "oxipng": "site_optimize_assets",
    "pa11y": "web_audit",
    "pandoc": "convert_text_format",
    "plantuml": "render_diagram",
    "realesrgan": "upscale_image",
    "rembg": "remove_background",
    "ruff": "code_check",
    "semgrep": "code_check",
    "shellcheck": "code_check",
    "soffice": "convert_documents",
    "srt": "edit_subtitles",
    "svgo": "site_optimize_assets",
    "tika": "extract_text",
    "typos": "code_check",
    "typst": "typeset_document",
}

#: Programy, których agent nie widzi w spisie i nie uruchamia: silnik samego agenta
#: (jego nazwa nie wychodzi do użytkownika) i obsługa kosza serwera.
UKRYTE = frozenset({"claude", "danaco-kosz-fuse", "kosz-fuse (zrodlo)"})

#: Programy, których ``run_program`` nie uruchamia, z powodem dla modelu. Usługa w tle
#: w piaskownicy bez sieci nie ma klientów i wisiałaby do limitu czasu; programy okienkowe
#: z tej listy nie mają trybu wsadowego.
NIEURUCHAMIALNE: dict[str, str] = {
    **dict.fromkeys(
        (
            "postgres",
            "pg_ctl",
            "valkey-server",
            "qdrant",
            "comfyui",
            "gradio",
            "uvicorn",
            "caddy",
            "pandoc-server",
            "playwright-mcp",
            "serena",
            "serena-agent",
            "serena-hooks",
            "mcp",
            "tiny-agents",
            "chrome-debug",
            "watchexec",
            "watchmedo",
            "docker",
            "systemctl",
            "mount",
            "logrotate",
        ),
        "usługa działająca w tle albo obsługa serwera — w piaskownicy bez sieci nie ma czego obsłużyć",
    ),
    **dict.fromkeys(
        ("htop", "top", "lnav", "jconsole", "rust-gdbgui", "audacity", "kdenlive", "shotcut"),
        "program interaktywny bez trybu wsadowego — użyj programu wsadowego z tej samej dziedziny",
    ),
    "ssh": "program sieciowy — piaskownica nie ma sieci",
}
PRZYROSTKI_USLUG = ("-server", "_server", "-serwer")


def uruchamialny(polecenie: str) -> str:
    """Pusty napis, gdy ``run_program`` może uruchomić program; inaczej powód odmowy."""
    if polecenie in UKRYTE:
        return "program niedostępny"
    if polecenie in NIEURUCHAMIALNE:
        return NIEURUCHAMIALNE[polecenie]
    if polecenie.endswith(PRZYROSTKI_USLUG):
        return NIEURUCHAMIALNE["postgres"]
    return ""


def dostep(polecenie: str) -> str:
    """Jak agent sięga po program: narzędzie dedykowane, ``run_program`` albo powód, że wcale."""
    if polecenie in NARZEDZIA_DEDYKOWANE:
        return f"narzędzie {NARZEDZIA_DEDYKOWANE[polecenie]} (pierwszy wybór), też run_program"
    powod = uruchamialny(polecenie)
    return f"niedostępne: {powod}" if powod else "run_program"


def wpisy_katalogu(rejestr: Path | None = None) -> list[dict[str, Any]]:
    """Wpisy katalogu serwera, których program istnieje na dysku — bez ukrytych i bez powtórzeń.

    Wpis bez programu na dysku pomija też generator indeksu serwera — to nieaktualny wpis,
    a nie coś, czego agent mógłby użyć.
    """
    rejestr = rejestr or REJESTR
    if not rejestr.is_dir():
        raise FileNotFoundError(f"nie ma katalogu {rejestr}")
    wpisy: dict[str, dict[str, Any]] = {}
    for plik in sorted(rejestr.glob("*.json")):
        try:
            dane = json.loads(plik.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for wpis in dane.get("narzedzia", []) if isinstance(dane, dict) else []:
            polecenie, sciezka = wpis.get("polecenie"), wpis.get("sciezka")
            if not polecenie or not sciezka or polecenie in UKRYTE or not Path(sciezka).exists():
                continue
            # Ta sama nazwa bywa w katalogu dwa razy (uruchamiacz i plik .jar): wygrywa wykonywalny.
            obecny = wpisy.get(polecenie)
            if obecny is None or (not os.access(obecny["sciezka"], os.X_OK) and os.access(sciezka, os.X_OK)):
                wpisy[polecenie] = {**wpis, "kategoria": wpis.get("kategoria") or "inne"}
    return list(wpisy.values())


def katalog_serwera(rejestr: Path | None = None) -> dict[str, str]:
    """Polecenia katalogu serwera z programem na dysku: polecenie → kategoria."""
    return {wpis["polecenie"]: wpis["kategoria"] for wpis in wpisy_katalogu(rejestr)}


def stan_przegladu() -> dict[str, Any]:
    """Zapisany stan przeglądu: data i rozpatrzone polecenia."""
    try:
        dane = json.loads(PRZEJRZANE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"przejrzano": "", "polecenia": []}
    return dane if isinstance(dane, dict) else {"przejrzano": "", "polecenia": []}


def do_przegladu(katalog: dict[str, str]) -> list[str]:
    """Polecenia, które wymagają decyzji: spoza trybu Kod, posortowane."""
    return sorted(polecenie for polecenie, kategoria in katalog.items() if kategoria not in TYLKO_TRYB_KOD)


def nowe_programy(rejestr: Path | None = None) -> list[str]:
    """Programy katalogu serwera, których nikt jeszcze nie rozpatrzył pod kątem agenta."""
    znane = set(stan_przegladu().get("polecenia") or [])
    return [polecenie for polecenie in do_przegladu(katalog_serwera(rejestr)) if polecenie not in znane]


def zapisz_przeglad(rejestr: Path | None = None) -> int:
    """Uznaje bieżący katalog za rozpatrzony; zwraca liczbę zapisanych poleceń."""
    polecenia = do_przegladu(katalog_serwera(rejestr))
    tresc = {"przejrzano": date.today().isoformat(), "polecenia": polecenia}
    PRZEJRZANE.write_text(json.dumps(tresc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return len(polecenia)


def opis_nowosci(nowe: list[str], pokaz: int = 20) -> str:
    """Zdanie dla diagnostyki i bramki: ile programów przybyło i jakie."""
    wykaz = ", ".join(nowe[:pokaz]) + (f" i {len(nowe) - pokaz} innych" if len(nowe) > pokaz else "")
    return (
        f"{len(nowe)} nowych programów serwera: {wykaz}. Agent ma je przez run_program; rozpatrz, "
        "czy któryś zasługuje na narzędzie dedykowane albo wzmiankę w instrukcji agenta "
        "(docs/LUKA-NARZEDZI.md), potem python -m nexus.programy_serwera --zapisz"
    )


def main() -> int:
    """Wypisuje nowe programy; z ``--zapisz`` uznaje bieżący katalog za rozpatrzony."""
    try:
        if "--zapisz" in sys.argv[1:]:
            print(f"zapisano stan przeglądu: {zapisz_przeglad()} poleceń")
            return 0
        nowe = nowe_programy()
    except FileNotFoundError as blad:
        print(f"katalog programów serwera niedostępny ({blad}) — nie ma czego porównać")
        return 0
    przejrzano = stan_przegladu().get("przejrzano") or "nigdy"
    print(opis_nowosci(nowe) if nowe else f"wszystkie programy serwera rozpatrzone (przegląd z {przejrzano})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
