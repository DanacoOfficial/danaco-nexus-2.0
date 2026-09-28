"""Programy serwera a agent: katalog ``/danaco/programy`` i droga do każdego programu.

Na serwerze stoi ponad 500 programów, a agent w rozmowie widział tylko te, które miały własne
narzędzie w ``nexus.tools`` — reszta była dla niego niewidoczna. 27 września 2026 wyszło to
w praktyce: model odpowiadał, że nie umie tworzyć muzyki, choć kompozytor stał na serwerze
od trzech dni. Właściciel ustalił wtedy, że Nexus ma mieć do użycia wszystkie programy serwera,
a 28 września — że agent nie dostaje gotowców robiących pracę za model: pełny wykaz programów
z opisem ma w instrukcji (``wykaz_dla_instrukcji``) i sam z nich korzysta przez ``run_program``.

Wykaz powstaje z katalogu serwera (``katalog/rejestr/*.json``) przy każdym zadaniu, więc program
dopisany do katalogu agent widzi od razu — bez przeglądu i bez zmian w kodzie Nexusa.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from nexus import sciezki_programow

REJESTR = Path(os.environ.get("NEXUS_REJESTR_PROGRAMOW", "/danaco/programy/katalog/rejestr"))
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

#: Programy, których agent nie widzi w spisie i nie uruchamia: silnik samego agenta
#: (jego nazwa nie wychodzi do użytkownika), obsługa kosza serwera i serwer poczty Stalwart
#: z jego narzędziem administracyjnym — to obsługa serwera, nie narzędzie do pracy użytkownika.
UKRYTE = frozenset({"claude", "danaco-kosz-fuse", "kosz-fuse (zrodlo)", "stalwart", "stalwart-cli"})

#: Usługi, na których działa sam Nexus (ns341156): nie są narzędziami agenta, więc wpis katalogu
#: z programem w tym katalogu — wprost albo przez dowiązanie — pomijamy bez względu na nazwę.
USLUGI = sciezki_programow.USLUGI

#: Programy, których ``run_program`` nie uruchamia, z powodem dla modelu. Usługi (postgres,
#: qdrant, valkey) są dozwolone — skrypt uruchamia je w tle i używa w tym samym wywołaniu;
#: tu zostaje obsługa samego serwera i programy wyłącznie okienkowe bez trybu wsadowego.
NIEURUCHAMIALNE: dict[str, str] = {
    **dict.fromkeys(
        ("docker", "systemctl", "mount", "logrotate"),
        "obsługa samego serwera — w piaskownicy nie ma czego obsłużyć",
    ),
    **dict.fromkeys(
        ("htop", "jconsole", "rust-gdbgui", "audacity", "kdenlive", "shotcut"),
        "program wyłącznie interaktywny — użyj wsadowego z tej samej dziedziny "
        "(top -b, melt dla projektów Kdenlive i Shotcut, sox i środowisko srodowiska/dzwiek dla dźwięku)",
    ),
    "ssh": "program sieciowy — piaskownica nie ma sieci",
}


def usluga_nexusa(sciezka: str | os.PathLike[str]) -> bool:
    """Program z katalogu usług samego Nexusa (``USLUGI``), także przez dowiązanie symboliczne."""
    return Path(os.path.realpath(sciezka)).is_relative_to(os.path.realpath(USLUGI))


def uruchamialny(polecenie: str) -> str:
    """Pusty napis, gdy ``run_program`` może uruchomić program; inaczej powód odmowy."""
    if polecenie in UKRYTE:
        return "program niedostępny"
    return NIEURUCHAMIALNE.get(polecenie, "")


def dostep(polecenie: str) -> str:
    """Jak agent sięga po program: ``run_program`` albo powód, że wcale."""
    powod = uruchamialny(polecenie)
    return f"niedostępne: {powod}" if powod else "run_program"


def wpisy_katalogu(rejestr: Path | None = None) -> list[dict[str, Any]]:
    """Wpisy katalogu serwera, których program istnieje na dysku — bez ukrytych, bez usług
    samego Nexusa (``USLUGI``) i bez powtórzeń.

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
            if usluga_nexusa(sciezka):
                continue
            # Ta sama nazwa bywa w katalogu dwa razy (uruchamiacz i plik .jar): wygrywa wykonywalny.
            obecny = wpisy.get(polecenie)
            if obecny is None or (not os.access(obecny["sciezka"], os.X_OK) and os.access(sciezka, os.X_OK)):
                wpisy[polecenie] = {**wpis, "kategoria": wpis.get("kategoria") or "inne"}
    return list(wpisy.values())


def katalog_serwera(rejestr: Path | None = None) -> dict[str, str]:
    """Polecenia katalogu serwera z programem na dysku: polecenie → kategoria."""
    return {wpis["polecenie"]: wpis["kategoria"] for wpis in wpisy_katalogu(rejestr)}


#: Kolejność działów w wykazie: najpierw to, o co użytkownicy proszą w rozmowie najczęściej.
KOLEJNOSC_DZIALOW = ("grafika", "tresci", "dane", "web", "kod", "testy", "bezpieczenstwo", "devops", "inne")


def _jednym_wierszem(tekst: str) -> str:
    return " ".join(str(tekst or "").split())


def wykaz_dla_instrukcji(rejestr: Path | None = None) -> str:
    """Pełny wykaz programów do instrukcji agenta: dział, nazwa, do czego służy, przykład wywołania.

    Pomija programy, których ``run_program`` nie uruchamia (``NIEURUCHAMIALNE``) — w wykazie
    byłyby obietnicą bez pokrycia. Pusty napis, gdy katalogu serwera nie ma.
    """
    try:
        wpisy = wpisy_katalogu(rejestr)
    except FileNotFoundError:
        return ""
    dzialy: dict[str, list[dict[str, Any]]] = {}
    for wpis in wpisy:
        if uruchamialny(wpis["polecenie"]):
            continue
        dzialy.setdefault(wpis["kategoria"], []).append(wpis)
    kolejnosc = [d for d in KOLEJNOSC_DZIALOW if d in dzialy] + sorted(set(dzialy) - set(KOLEJNOSC_DZIALOW))
    czesci: list[str] = []
    for dzial in kolejnosc:
        nazwa = NAZWY_DZIALOW.get(dzial, dzial)
        czesci.append(f"### {nazwa[:1].upper()}{nazwa[1:]}")
        for wpis in sorted(dzialy[dzial], key=lambda w: w["polecenie"].lower()):
            wiersz = f"- `{wpis['polecenie']}` — {_jednym_wierszem(wpis.get('do_czego'))}"
            wywolanie = _jednym_wierszem(wpis.get("wywolanie"))
            if wywolanie:
                wiersz += f" Np. `{wywolanie}`"
            czesci.append(wiersz)
    return "\n".join(czesci)


def liczba_programow(rejestr: Path | None = None) -> int:
    """Ile programów agent ma w wykazie (0, gdy katalogu serwera nie ma)."""
    try:
        return sum(1 for wpis in wpisy_katalogu(rejestr) if not uruchamialny(wpis["polecenie"]))
    except FileNotFoundError:
        return 0
