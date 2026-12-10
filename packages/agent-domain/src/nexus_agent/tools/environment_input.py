# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/environment_input.py
# Responsibility:   Implements environment_input.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Parametry narzędzia ``srodowisko``, opis dla modelu i rejestr pobranych instrukcji maszyn."""

from __future__ import annotations

import threading
import uuid
from typing import Any, Literal

from pydantic import Field

from nexus_agent.tools.base import (
    ToolInput,
)

#: Stała wskazuje katalog pracy w maszynie każdej strefy (projekt po ``przeslij``) i location
#: programów.
WORK_DIRECTORY = {
    "windows": "C:\\praca",
    "linux": "/home/danaco/praca",
    "android": "przesłane (wejscie/)",
}


SYSTEM_NAME = {"windows": "Windows", "android": "Android", "linux": "Linux"}


#: Operacje, które nie wchodzą na maszynę — dozwolone przed pobraniem instrukcji maszyny.
WITHOUT_INPUT = frozenset({"stan", "wykaz", "instrukcja"})


MAX_INSTRUCTIONS = 40_000


#: Maszyny, których instrukcję agent pobrał w danym zadaniu: identyfikator przebiegu — strefy.
#: Serwer
#: narzędzi to jeden proces na zadanie, jak przy obowiązku opisu programów (``tools.programy``).
_KNOWN: dict[uuid.UUID, set[str]] = {}


_KNOWN_LOCK = threading.Lock()


def mark_known(run_id: uuid.UUID, zone: str) -> None:
    with _KNOWN_LOCK:
        _KNOWN.setdefault(run_id, set()).add(zone)


def known(run_id: uuid.UUID) -> frozenset[str]:
    with _KNOWN_LOCK:
        return frozenset(_KNOWN.get(run_id, ()))


class EnvironmentInput(ToolInput):
    operation: Literal[
        "stan",
        "wykaz",
        "instrukcja",
        "start",
        "przeslij",
        "przeslij_program",
        "polecenie",
        "pobierz",
        "ekran",
        "sterowanie",
        "instaluj",
        "uruchom",
        "dziennik",
        "ui",
        "koniec",
    ] = Field(
        description="stan — strefa, gniazda, kolejka; wykaz — programy w systemie maszyny i czego \
brakuje, "
        "dostęp i limity; instrukcja — instrukcja pracy w maszynie (obowiązkowa w zadaniu przed \
start "
        "i każdą "
        "operacją poza stan, wykaz, instrukcja); start — sesja z czystego systemu (czeka w \
kolejce, "
        "gdy zajęte); przeslij — projekt (albo wskazane `paths` projektu) do maszyny; \
przeslij_program — "
        "program z katalogu programów serwera do maszyny (przeróbki programów tylko tam); \
polecenie — "
        "PowerShell (windows), bash (linux) albo powłoka urządzenia (android); pobierz — wyniki do "
        "wyniki-<strefa>/ w projekcie; ekran — zrzut ekranu (windows, android); sterowanie — \
dotyk, mysz, "
        "klawiatura; instaluj, uruchom, dziennik (logcat), ui (drzewo interfejsu) — android; \
koniec — "
        "maszyna i wszystko w niej znika (zawsze na końcu pracy)."
    )
    zone: Literal["windows", "android", "linux"] = Field(
        "windows",
        description="System: windows (Windows 11), android (emulator Android 15, Google APIs, "
        "bez Sklepu Play), linux (Debian 13, sudo, bez grafiki).",
    )
    profile: Literal["", "telefon", "tablet"] = Field(
        "", description="android, start: telefon (1080×2400, domyślnie) albo tablet (1600×2560)."
    )
    project: str = Field(
        "",
        description="Nazwa projektu z modułu Kod (przeslij, pobierz). "
        "W sesji Kod pomiń — to bieżący projekt.",
    )
    command: str = Field(
        "",
        description='operacja polecenie: windows — PowerShell w C:\\praca (np. "dotnet build -c \
Release"); '
        "linux — bash w /home/danaco/praca (sudo bez hasła, apt działa); android — powłoka \
urządzenia "
        '(np. "am instrument -w pl.firma.app.test/androidx.test.runner.AndroidJUnitRunner"). Kod \
wyjścia '
        "wraca w wyniku.",
    )
    time_s: int = Field(
        1800, ge=10, le=7200, description="Limit czasu polecenia w sekundach (do 7200)."
    )
    desktop: bool = Field(
        False,
        description="windows: true = uruchom w sesji pulpitu (program z oknem do testu \
interfejsu); wraca od "
        "razu, wyjście programu w .srodowisko\\<nazwa>.log w C:\\praca.",
    )
    paths: list[str] = Field(
        default_factory=list,
        description="pobierz: ścieżki wyników — windows i linux względem katalogu pracy, z * w \
nazwie "
        '(np. ["bin/Release/net10.0/publish", "*.msi"]); android — w urządzeniu (np. '
        '["/sdcard/Download/raport.txt", "/sdcard/Pictures/*"]). przeslij: zamiast całego \
projektu tylko '
        'te ścieżki projektu (np. ["build/app/outputs/flutter-apk/app-release.apk"]).',
    )
    replace: bool = Field(
        False,
        description=(
            "przeslij: true = katalog pracy staje się dokładną kopią projektu (usuwa resztę)."
        ),
    )
    program: str = Field(
        "",
        description="przeslij_program: program z katalogu programów serwera — ścieżka (np. \
code/bundletool) "
        "albo nazwa polecenia (np. scrcpy). Trafia do maszyny (linux: \
/home/danaco-nexus/danaco-programs/<nazwa>, "
        "windows: C:\\praca\\programy\\<nazwa>, android: /data/local/tmp/programy/<nazwa>); tam go "
        "przerabiasz i budujesz.",
    )
    file: str = Field(
        "", description="android, instaluj: .apk albo .aab z przesłanych (ścieżka jak w projekcie)."
    )
    package: str = Field(
        "", description="android: pakiet aplikacji (uruchom, dziennik), np. pl.firma.app."
    )
    activity: str = Field(
        "", description="android, uruchom: aktywność (domyślnie aktywność startowa)."
    )
    lines: int = Field(
        500, ge=10, le=5000, description="android, dziennik: ile ostatnich wierszy logcat."
    )
    filter_: str = Field("", description='android, dziennik: filtr logcat, np. "flutter:V *:S".')
    actions: list[dict[str, Any]] = Field(
        default_factory=list,
        description='sterowanie, po kolei: {"klik": [x, y]}, {"podwojny": [x, y]}, {"czekaj": \
1.5}, '
        '{"klawisz": "enter"|"tab"|…}; windows: {"prawy": [x, y]}, {"ruch": [x, y]}, {"pisz": \
"ASCII"}, '
        '{"wklej": "dowolny tekst"} (przez schowek), klawisze "ctrl-a", "alt-f4"; '
        'android: {"dlugi": [x, y]}, {"przesun": {"od": [x, y], "do": [x, y], "ms": 300}}, '
        '{"pisz": "ASCII"}, klawisze "wstecz", "home", "enter", "del". Po akcjach wraca zrzut \
ekranu.',
    )
    wait_s: int = Field(
        900,
        ge=0,
        le=3600,
        description="start: ile czekać w kolejce, gdy wszystkie maszyny strefy są zajęte.",
    )


DESCRIPTION = """Prawdziwe systemy do budowy i testów aplikacji, każdy jako jednorazowa maszyna \
(wykaz maszyn
z jednym zdaniem opisu jest w instrukcji serwera narzędzi):
• windows — Windows 11 do aplikacji .NET (WPF, WinForms, WinUI 3, MAUI-Windows), Electron, \
Python, Rust
i instalatorów MSI/NSIS. Windows jest dostępny — nigdy nie mów, że brak środowiska Windows.
• android — emulator Android 15 (API 35, Google APIs, bez Sklepu Play), profil telefon albo tablet:
instaluj APK/AAB (bundletool), uruchom, ekran, sterowanie (dotyk, przesunięcie, tekst, klawisze),
ui (drzewo interfejsu z punktami do kliknięcia), dziennik (logcat), polecenie (powłoka urządzenia,
np. am instrument). APK budujesz na serwerze (run_program: flutter build apk, gradle), przesyłasz
operacją przeslij z polem `paths`, potem instaluj.
• linux — Debian 13 z narzędziami budowy, sudo bez hasła i internetem, bez grafiki.
Co dokładnie jest w systemie maszyny i czego brakuje: operacja wykaz. Przed wejściem na maszynę
obowiązkowo operacja instrukcja dla tej strefy (raz w zadaniu) — bez niej start i dalsze operacje
są odrzucane. Kolejność: instrukcja → start → przeslij → polecenie / instaluj / uruchom → ekran /
sterowanie → pobierz → koniec.
Każda sesja startuje z czystego systemu (Android i Linux ok. 10 s, Windows ok. 20 s) i po końcu \
znika
cała — czego nie pobierzesz, przepada. Strefa ma dwie maszyny i kolejkę: gdy obie pracują, start \
czeka.
Programu z katalogu programów serwera nigdy nie zmieniasz na miejscu: gdy projekt wymaga przeróbki
programu (łatka, przebudowa, inna wersja), przeslij_program kopiuje go do maszyny i tam go \
zmieniasz."""

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
