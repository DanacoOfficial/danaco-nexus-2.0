"""Strefy środowisk: prawdziwy Windows 11, Android 15 i Linux (Debian 13) do budowy i testów aplikacji.

Maszyny stoją poza Nexusem: usługa ``danaco-srodowiska`` (konto techniczne z dostępem do Dockera
i KVM) trzyma w każdej strefie jeden wzorzec, stałą liczbę gniazd (maszyn) i kolejkę z priorytetami
(produkcja Nexusa przed pracą właściciela i agentów) — każda sesja startuje z czystego obrazu
wzorcowego na własnej warstwie różnicowej, a po końcu sesji warstwa i katalog wymiany znikają.
Program z ``/danaco/programy``, który projekt musi przerobić, trafia do maszyny operacją
``przeslij_program`` — katalog programów zostaje tylko do odczytu. Nexus łączy się z usługą
gniazdem uniksowym (``Settings.environments_socket``) z serwera
MCP, który działa poza piaskownicą — piaskownica nie dostaje ani tego gniazda, ani Dockera, ani KVM,
więc kod klienta nie ma drogi do roota serwera.

Tożsamość zadania (konto i rozmowa) bierze się ze zmiennych serwera MCP ustawionych przez runner,
nie z argumentów modelu: zadanie nie może podszyć się pod cudzą sesję. Projekt to katalog sesji
modułu Kod (``NEXUS_KATALOG_PROJEKTU``) albo projekt konta wskazany nazwą. Projekt idzie do maszyny
archiwum tar bez dowiązań; wyniki wracają do ``wyniki-<strefa>/`` w projekcie po sprawdzeniu ścieżek.
"""

from __future__ import annotations

import io
import json
import os
import re
import select
import socket
import stat
import tarfile
import tempfile
import threading
import time
import uuid
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from PIL import Image
from pydantic import Field

from nexus_agent.programs import catalog as program_catalog
from nexus_agent.engine.code_workspaces import ZMIENNA_KATALOG_PROJEKTU, projekt_konta
from nexus_agent.tools.base import ToolContext, ToolError, ToolInput, ToolResult, image_preview, registry

#: Katalogi pomijane przy przesyłaniu projektu (zależności i pamięci podręczne — maszyna pobiera
#: własne, a ich kopia byłaby dla innego systemu).
POMIJANE = (".git", "node_modules", ".venv", "venv", "__pycache__", ".dart_tool", ".gradle", ".pnpm-store")
MAX_PROJEKT_B = 2 * 1024**3
MAX_WYNIKI_B = 2 * 1024**3
MAX_WYJSCIE = 8000
MAX_NAGLOWEK = 64 * 1024
ZAKAZANE_ZNAKI = re.compile(r'[\x00-\x1f<>:"|?*\\]')
CZAS_POLACZENIA_S = 10


class BladSrodowiska(ToolError):
    """Odpowiedź usługi stref z odmową albo błędem (opis dla modelu)."""


# --- protokół usługi ---------------------------------------------------------------------------


class _Polaczenie:
    """Jedno żądanie do usługi: nagłówek JSON (+ dane), odpowiedź jako ramki JSON (+ dane)."""

    def __init__(self, ctx: ToolContext) -> None:
        sciezka = ctx.settings.environments_socket
        if not sciezka:
            raise BladSrodowiska("Strefy środowisk są wyłączone w konfiguracji tej instalacji.")
        self.ctx = ctx
        self.gniazdo = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.gniazdo.settimeout(CZAS_POLACZENIA_S)
        try:
            self.gniazdo.connect(sciezka)
        except OSError as blad:
            self.gniazdo.close()
            raise BladSrodowiska(
                "Usługa stref środowisk nie odpowiada — powiedz użytkownikowi, że maszyny (Windows, Android, "
                "Linux) są chwilowo niedostępne po stronie serwera (to awaria, a nie brak Windows)."
            ) from blad
        self.gniazdo.setblocking(False)
        self.bufor = b""

    def wyslij(self, naglowek: dict[str, Any], plik: Path | None = None) -> None:
        if plik is not None:
            naglowek = {**naglowek, "rozmiar": plik.stat().st_size}
        self._sendall((json.dumps(naglowek, ensure_ascii=False) + "\n").encode("utf-8"))
        if plik is not None:
            with plik.open("rb") as zrodlo:
                while porcja := zrodlo.read(1024 * 1024):
                    self._sendall(porcja)

    def _sendall(self, dane: bytes) -> None:
        widok = memoryview(dane)
        while widok:
            self.ctx.check_cancelled()
            _, gotowe, _ = select.select([], [self.gniazdo], [], 1.0)
            if gotowe:
                wyslano = self.gniazdo.send(widok)
                widok = widok[wyslano:]

    def _porcja(self) -> bytes:
        while True:
            self.ctx.check_cancelled()
            gotowe, _, _ = select.select([self.gniazdo], [], [], 1.0)
            if gotowe:
                dane = self.gniazdo.recv(1024 * 1024)
                if not dane:
                    raise BladSrodowiska("Usługa stref zamknęła połączenie przed końcem odpowiedzi.")
                return dane

    def _wiersz(self) -> dict[str, Any]:
        while b"\n" not in self.bufor:
            if len(self.bufor) > MAX_NAGLOWEK:
                raise BladSrodowiska("Nieprawidłowa odpowiedź usługi stref.")
            self.bufor += self._porcja()
        wiersz, _, self.bufor = self.bufor.partition(b"\n")
        return json.loads(wiersz)

    def _dane(self, ile: int, cel: Any) -> None:
        while ile > 0:
            if not self.bufor:
                self.bufor = self._porcja()
            porcja, self.bufor = self.bufor[:ile], self.bufor[ile:]
            cel.write(porcja)
            ile -= len(porcja)

    def odpowiedz(self, cel_danych: Any = None, wyjscie: list[str] | None = None) -> dict[str, Any]:
        """Czyta ramki do końca; zwraca wynik albo zgłasza odmowę usługi jako błąd narzędzia."""
        try:
            while True:
                ramka = self._wiersz()
                typ = ramka.get("typ")
                if typ == "postep":
                    self.ctx.progress(str(ramka.get("tekst", ""))[:200])
                elif typ == "wyjscie" and wyjscie is not None:
                    tekst = str(ramka.get("tekst", ""))
                    wyjscie.append(tekst)
                    ostatni = tekst.strip().splitlines()[-1:] if tekst.strip() else []
                    if ostatni:
                        self.ctx.progress(ostatni[0][:200])
                elif typ == "dane":
                    self._dane(
                        int(ramka.get("rozmiar", 0)), cel_danych if cel_danych is not None else io.BytesIO()
                    )
                elif typ == "koniec":
                    if not ramka.get("ok"):
                        raise BladSrodowiska(str(ramka.get("blad") or "odmowa usługi stref"))
                    wynik = ramka.get("wynik")
                    return wynik if isinstance(wynik, dict) else {"wynik": wynik}
        finally:
            self.gniazdo.close()


def _zadanie(ctx: ToolContext) -> str:
    rozmowa = os.environ.get("NEXUS_CONVERSATION_ID", "") or str(ctx.run_id)
    return f"nexus:{ctx.owner_id}:{rozmowa}"


def _zapytaj(
    ctx: ToolContext,
    naglowek: dict[str, Any],
    plik: Path | None = None,
    cel_danych: Any = None,
    wyjscie: list[str] | None = None,
) -> dict[str, Any]:
    polaczenie = _Polaczenie(ctx)
    polaczenie.wyslij({**naglowek, "zadanie": _zadanie(ctx)}, plik)
    return polaczenie.odpowiedz(cel_danych, wyjscie)


# --- projekt i wyniki ----------------------------------------------------------------------------


def katalog_projektu(ctx: ToolContext, nazwa: str) -> Path:
    """Projekt sesji modułu Kod albo projekt konta o podanej nazwie."""
    if nazwa:
        sciezka = projekt_konta(ctx.settings, nazwa, ctx.owner_id)
        if sciezka is None:
            raise ToolError(f"Projekt „{nazwa}” nie istnieje w module Kod.")
        return sciezka
    sesja = os.environ.get(ZMIENNA_KATALOG_PROJEKTU, "")
    if sesja and Path(sesja).is_dir():
        return Path(sesja)
    raise ToolError("Podaj `projekt` — nazwę projektu z modułu Kod (poza sesją Kod projekt nie jest znany).")


def spakuj_projekt(katalog: Path, archiwum: Path) -> tuple[int, int]:
    """Zwykłe pliki projektu do tar.gz: bez dowiązań, bez katalogów zależności i bez wyników stref."""
    plikow = bajtow = 0
    with tarfile.open(archiwum, "w:gz", compresslevel=3) as tar:
        for korzen, katalogi, nazwy in os.walk(katalog, followlinks=False):
            wzgledny = os.path.relpath(korzen, katalog)
            katalogi[:] = sorted(
                k
                for k in katalogi
                if k not in POMIJANE
                and not os.path.islink(os.path.join(korzen, k))
                and not (wzgledny == "." and k.startswith("wyniki-"))
                and not ZAKAZANE_ZNAKI.search(k)
            )
            for nazwa in sorted(nazwy):
                pelna = os.path.join(korzen, nazwa)
                opis = os.lstat(pelna)
                if not stat.S_ISREG(opis.st_mode) or ZAKAZANE_ZNAKI.search(nazwa):
                    continue
                bajtow += opis.st_size
                if bajtow > MAX_PROJEKT_B:
                    raise ToolError("Projekt przekracza 2 GB (bez zależności) — maszyna przyjmuje mniejsze.")
                plikow += 1
                info = tar.gettarinfo(pelna, arcname=os.path.relpath(pelna, katalog))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                with open(pelna, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as zrodlo:
                    tar.addfile(info, zrodlo)
    return plikow, bajtow


def _wzgledna(nazwa: str) -> PurePosixPath:
    czesci = [c for c in nazwa.replace("\\", "/").split("/") if c not in ("", ".")]
    if not czesci or nazwa.startswith("/") or any(c == ".." or ZAKAZANE_ZNAKI.search(c) for c in czesci):
        raise ToolError(f"Archiwum wyników zawiera niedozwoloną ścieżkę: {nazwa!r}")
    return PurePosixPath(*czesci)


def rozpakuj_wyniki(archiwum: Path, cel: Path) -> list[str]:
    """Wyniki do ``cel`` (w projekcie): tylko zwykłe pliki i katalogi, bez wyjścia poza ``cel``."""
    if cel.is_symlink():
        raise ToolError(f"{cel.name} w projekcie jest dowiązaniem — wyników tam nie zapiszę.")
    cel.mkdir(exist_ok=True)
    zapisane: list[str] = []
    with tarfile.open(archiwum, "r:*") as tar:
        czlony = tar.getmembers()
        if sum(max(c.size, 0) for c in czlony) > MAX_WYNIKI_B:
            raise ToolError("Wyniki przekraczają 2 GB.")
        for czlon in czlony:
            wzgledna = _wzgledna(czlon.name)
            if not (czlon.isfile() or czlon.isdir()):
                raise ToolError(f"Archiwum wyników zawiera dowiązanie albo plik specjalny: {czlon.name!r}")
            docelowa = cel.joinpath(*wzgledna.parts)
            biezaca = cel
            for czesc in wzgledna.parts[:-1]:
                biezaca = biezaca / czesc
                if biezaca.is_symlink():
                    raise ToolError(f"Dowiązanie na ścieżce wyników: {biezaca.relative_to(cel)}")
                biezaca.mkdir(exist_ok=True)
            if czlon.isdir():
                if docelowa.is_symlink():
                    raise ToolError(f"Dowiązanie na ścieżce wyników: {wzgledna}")
                docelowa.mkdir(exist_ok=True)
                continue
            if docelowa.is_symlink():
                raise ToolError(f"Dowiązanie na ścieżce wyników: {wzgledna}")
            if docelowa.is_file():
                docelowa.unlink()
            zrodlo = tar.extractfile(czlon)
            if zrodlo is None:
                continue
            deskryptor = os.open(docelowa, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o664)
            with os.fdopen(deskryptor, "wb") as plik:
                while porcja := zrodlo.read(1024 * 1024):
                    plik.write(porcja)
            zapisane.append(str(wzgledna))
    return zapisane


def _zapisz_w_projekcie(katalog: Path, wzgledna: str, dane: bytes) -> str | None:
    """Zapis pliku (zrzut, dziennik) w ``wyniki-<strefa>/`` projektu; dowiązania przerywają zapis."""
    sciezka = katalog
    czesci = PurePosixPath(wzgledna).parts
    for czesc in czesci[:-1]:
        sciezka = sciezka / czesc
        if sciezka.is_symlink():
            return None
        sciezka.mkdir(exist_ok=True)
    plik = sciezka / czesci[-1]
    try:
        deskryptor = os.open(plik, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o664)
    except OSError:
        return None
    with os.fdopen(deskryptor, "wb") as zapis:
        zapis.write(dane)
    return wzgledna


# --- narzędzie ---------------------------------------------------------------------------------


#: Katalog pracy w maszynie każdej strefy (projekt po ``przeslij``) i miejsce programów.
KATALOG_PRACY = {"windows": "C:\\praca", "linux": "/home/danaco/praca", "android": "przesłane (wejscie/)"}
NAZWA_SYSTEMU = {"windows": "Windows", "android": "Android", "linux": "Linux"}


#: Operacje, które nie wchodzą na maszynę — dozwolone przed pobraniem instrukcji maszyny.
BEZ_WEJSCIA = frozenset({"stan", "wykaz", "instrukcja"})
MAX_INSTRUKCJI = 40_000

#: Maszyny, których instrukcję agent pobrał w danym zadaniu: identyfikator przebiegu → strefy. Serwer
#: narzędzi to jeden proces na zadanie, jak przy obowiązku opisu programów (``tools.programy``).
_POZNANE: dict[uuid.UUID, set[str]] = {}
_POZNANE_BLOKADA = threading.Lock()


def oznacz_poznana(run_id: uuid.UUID, strefa: str) -> None:
    with _POZNANE_BLOKADA:
        _POZNANE.setdefault(run_id, set()).add(strefa)


def poznane(run_id: uuid.UUID) -> frozenset[str]:
    with _POZNANE_BLOKADA:
        return frozenset(_POZNANE.get(run_id, ()))


class SrodowiskoInput(ToolInput):
    operacja: Literal[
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
        description="stan — strefa, gniazda, kolejka; wykaz — programy w systemie maszyny i czego brakuje, "
        "dostęp i limity; instrukcja — instrukcja pracy w maszynie (obowiązkowa w zadaniu przed start "
        "i każdą "
        "operacją poza stan, wykaz, instrukcja); start — sesja z czystego systemu (czeka w kolejce, "
        "gdy zajęte); przeslij — projekt (albo wskazane `sciezki` projektu) do maszyny; przeslij_program — "
        "program z katalogu programów serwera do maszyny (przeróbki programów tylko tam); polecenie — "
        "PowerShell (windows), bash (linux) albo powłoka urządzenia (android); pobierz — wyniki do "
        "wyniki-<strefa>/ w projekcie; ekran — zrzut ekranu (windows, android); sterowanie — dotyk, mysz, "
        "klawiatura; instaluj, uruchom, dziennik (logcat), ui (drzewo interfejsu) — android; koniec — "
        "maszyna i wszystko w niej znika (zawsze na końcu pracy)."
    )
    strefa: Literal["windows", "android", "linux"] = Field(
        "windows",
        description="System: windows (Windows 11), android (emulator Android 15, Google APIs, "
        "bez Sklepu Play), linux (Debian 13, sudo, bez grafiki).",
    )
    profil: Literal["", "telefon", "tablet"] = Field(
        "", description="android, start: telefon (1080×2400, domyślnie) albo tablet (1600×2560)."
    )
    projekt: str = Field(
        "",
        description="Nazwa projektu z modułu Kod (przeslij, pobierz). "
        "W sesji Kod pomiń — to bieżący projekt.",
    )
    polecenie: str = Field(
        "",
        description='operacja polecenie: windows — PowerShell w C:\\praca (np. "dotnet build -c Release"); '
        "linux — bash w /home/danaco/praca (sudo bez hasła, apt działa); android — powłoka urządzenia "
        '(np. "am instrument -w pl.firma.app.test/androidx.test.runner.AndroidJUnitRunner"). Kod wyjścia '
        "wraca w wyniku.",
    )
    czas_s: int = Field(1800, ge=10, le=7200, description="Limit czasu polecenia w sekundach (do 7200).")
    pulpit: bool = Field(
        False,
        description="windows: true = uruchom w sesji pulpitu (program z oknem do testu interfejsu); wraca od "
        "razu, wyjście programu w .srodowisko\\<nazwa>.log w C:\\praca.",
    )
    sciezki: list[str] = Field(
        default_factory=list,
        description="pobierz: ścieżki wyników — windows i linux względem katalogu pracy, z * w nazwie "
        '(np. ["bin/Release/net10.0/publish", "*.msi"]); android — w urządzeniu (np. '
        '["/sdcard/Download/raport.txt", "/sdcard/Pictures/*"]). przeslij: zamiast całego projektu tylko '
        'te ścieżki projektu (np. ["build/app/outputs/flutter-apk/app-release.apk"]).',
    )
    zastap: bool = Field(
        False, description="przeslij: true = katalog pracy staje się dokładną kopią projektu (usuwa resztę)."
    )
    program: str = Field(
        "",
        description="przeslij_program: program z katalogu programów serwera — ścieżka (np. kod/bundletool) "
        "albo nazwa polecenia (np. scrcpy). Trafia do maszyny (linux: /home/danaco/programy/<nazwa>, "
        "windows: C:\\praca\\programy\\<nazwa>, android: /data/local/tmp/programy/<nazwa>); tam go "
        "przerabiasz i budujesz.",
    )
    plik: str = Field(
        "", description="android, instaluj: .apk albo .aab z przesłanych (ścieżka jak w projekcie)."
    )
    pakiet: str = Field("", description="android: pakiet aplikacji (uruchom, dziennik), np. pl.firma.app.")
    aktywnosc: str = Field("", description="android, uruchom: aktywność (domyślnie aktywność startowa).")
    linie: int = Field(500, ge=10, le=5000, description="android, dziennik: ile ostatnich wierszy logcat.")
    filtr: str = Field("", description='android, dziennik: filtr logcat, np. "flutter:V *:S".')
    akcje: list[dict[str, Any]] = Field(
        default_factory=list,
        description='sterowanie, po kolei: {"klik": [x, y]}, {"podwojny": [x, y]}, {"czekaj": 1.5}, '
        '{"klawisz": "enter"|"tab"|…}; windows: {"prawy": [x, y]}, {"ruch": [x, y]}, {"pisz": "ASCII"}, '
        '{"wklej": "dowolny tekst"} (przez schowek), klawisze "ctrl-a", "alt-f4"; '
        'android: {"dlugi": [x, y]}, {"przesun": {"od": [x, y], "do": [x, y], "ms": 300}}, '
        '{"pisz": "ASCII"}, klawisze "wstecz", "home", "enter", "del". Po akcjach wraca zrzut ekranu.',
    )
    czekaj_s: int = Field(
        900, ge=0, le=3600, description="start: ile czekać w kolejce, gdy wszystkie maszyny strefy są zajęte."
    )


OPIS = """Prawdziwe systemy do budowy i testów aplikacji, każdy jako jednorazowa maszyna (wykaz maszyn
z jednym zdaniem opisu jest w instrukcji serwera narzędzi):
• windows — Windows 11 do aplikacji .NET (WPF, WinForms, WinUI 3, MAUI-Windows), Electron, Python, Rust
i instalatorów MSI/NSIS. Windows jest dostępny — nigdy nie mów, że brak środowiska Windows.
• android — emulator Android 15 (API 35, Google APIs, bez Sklepu Play), profil telefon albo tablet:
instaluj APK/AAB (bundletool), uruchom, ekran, sterowanie (dotyk, przesunięcie, tekst, klawisze),
ui (drzewo interfejsu z punktami do kliknięcia), dziennik (logcat), polecenie (powłoka urządzenia,
np. am instrument). APK budujesz na serwerze (run_program: flutter build apk, gradle), przesyłasz
operacją przeslij ze `sciezki`, potem instaluj.
• linux — Debian 13 z narzędziami budowy, sudo bez hasła i internetem, bez grafiki.
Co dokładnie jest w systemie maszyny i czego brakuje: operacja wykaz. Przed wejściem na maszynę
obowiązkowo operacja instrukcja dla tej strefy (raz w zadaniu) — bez niej start i dalsze operacje
są odrzucane. Kolejność: instrukcja → start → przeslij → polecenie / instaluj / uruchom → ekran /
sterowanie → pobierz → koniec.
Każda sesja startuje z czystego systemu (Android i Linux ok. 10 s, Windows ok. 20 s) i po końcu znika
cała — czego nie pobierzesz, przepada. Strefa ma dwie maszyny i kolejkę: gdy obie pracują, start czeka.
Programu z katalogu programów serwera nigdy nie zmieniasz na miejscu: gdy projekt wymaga przeróbki
programu (łatka, przebudowa, inna wersja), przeslij_program kopiuje go do maszyny i tam go zmieniasz."""


def spakuj_wybrane(katalog: Path, sciezki: list[str], archiwum: Path) -> tuple[int, int]:
    """Wskazane pliki i katalogi projektu (ścieżki względne) do tar.gz — bez dowiązań."""
    plikow = bajtow = 0
    with tarfile.open(archiwum, "w:gz", compresslevel=3) as tar:
        for tekst in sciezki:
            wzgledna = _wzgledna(tekst)
            pelna = katalog.joinpath(*wzgledna.parts)
            biezaca = katalog
            for czesc in wzgledna.parts:
                biezaca = biezaca / czesc
                if biezaca.is_symlink():
                    raise ToolError(f"Dowiązanie w ścieżce {tekst} — nie przesyłam.")
            if not pelna.exists():
                raise ToolError(f"Nie ma {tekst} w projekcie.")
            kandydaci = [pelna] if pelna.is_file() else sorted(p for p in pelna.rglob("*") if p.is_file())
            for plik in kandydaci:
                if plik.is_symlink() or not plik.is_file():
                    continue
                bajtow += plik.stat().st_size
                if bajtow > MAX_PROJEKT_B:
                    raise ToolError("Przesyłane pliki przekraczają 2 GB.")
                plikow += 1
                info = tar.gettarinfo(plik, arcname=str(plik.relative_to(katalog)))
                info.uid = info.gid = 0
                info.uname = info.gname = ""
                with open(plik, "rb", opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW)) as zrodlo:
                    tar.addfile(info, zrodlo)
    return plikow, bajtow


def _ekran(
    ctx: ToolContext, args: SrodowiskoInput, baza: dict[str, Any], dane_wyniku: dict[str, Any]
) -> ToolResult:
    bufor = io.BytesIO()
    _zapytaj(ctx, {**baza, "op": "ekran"}, cel_danych=bufor)
    png = bufor.getvalue()
    try:
        obraz = Image.open(io.BytesIO(png))
        szerokosc, wysokosc = obraz.size
        podglad = image_preview(obraz)
    except OSError as blad:
        raise ToolError("Zrzut ekranu jest nieczytelny.") from blad
    projekt = _projekt_opcjonalny(ctx, args.projekt)
    zapis = None
    if projekt is not None:
        zapis = _zapisz_w_projekcie(
            projekt, f"wyniki-{args.strefa}/ekrany/ekran-{time.strftime('%Y%m%d-%H%M%S')}.png", png
        )
    return ToolResult(
        data={
            **dane_wyniku,
            "ekran": {"szerokosc": szerokosc, "wysokosc": wysokosc},
            "zrzut_w_projekcie": zapis,
        },
        summary=f"Zrzut ekranu {NAZWA_SYSTEMU[args.strefa]} {szerokosc}×{wysokosc}",
        images=[podglad],
    )


@registry.register("srodowisko", OPIS, SrodowiskoInput)
def srodowisko(ctx: ToolContext, args: SrodowiskoInput) -> ToolResult:  # noqa: C901
    if ctx.gosc:
        raise ToolError(
            "Maszyny Windows, Android i Linux są dostępne w planach z subskrypcją, nie na koncie próbnym."
        )
    baza = {"strefa": args.strefa}
    op = args.operacja
    system = NAZWA_SYSTEMU[args.strefa]
    if op == "wykaz":
        wykaz = program_catalog.wykaz_maszyny(args.strefa)
        if wykaz is None:
            raise ToolError(f"Nie ma wykazu maszyny {args.strefa} na tym serwerze.")
        return ToolResult(data=wykaz, summary=f"Wykaz maszyny {system} ({wykaz['system']})")
    if op == "instrukcja":
        id_, tresc = program_catalog.instrukcja_maszyny(args.strefa)
        if not id_:
            raise ToolError(f"Nie ma instrukcji maszyny {args.strefa} na tym serwerze.")
        oznacz_poznana(ctx.run_id, args.strefa)
        dane = {"strefa": args.strefa, "instrukcja": id_, "tresc": tresc[:MAX_INSTRUKCJI]}
        if len(tresc) > MAX_INSTRUKCJI:
            dane["ucieto"] = f"instrukcja ma {len(tresc)} znaków; pokazano pierwsze {MAX_INSTRUKCJI}"
        return ToolResult(data=dane, summary=f"Instrukcja maszyny {system}")
    if op not in BEZ_WEJSCIA and args.strefa not in poznane(ctx.run_id):
        raise ToolError(
            "Najpierw pobierz instrukcję maszyny: "
            f"srodowisko(operacja='instrukcja', strefa='{args.strefa}'). "
            "Instrukcję maszyny pobierasz obowiązkowo w zadaniu przed wejściem na nią; potem ponów operację."
        )
    if op in ("instaluj", "uruchom", "dziennik", "ui") and args.strefa != "android":
        raise ToolError(f"Operacja {op} dotyczy strefy android.")
    if op == "stan":
        wynik = _zapytaj(ctx, {**baza, "op": "stan"})
        return ToolResult(
            data=_bez_sciezek(wynik),
            summary=f"Strefa {args.strefa}: zajęte maszyny {len(wynik.get('sesje') or [])}"
            f" z {wynik.get('gniazda', 1)}",
        )
    if op == "start":
        wynik = _zapytaj(ctx, {**baza, "op": "start", "czekaj_s": args.czekaj_s, "profil": args.profil})
        dane = {**_bez_sciezek(wynik)}
        if args.strefa in ("windows", "linux"):
            dane["katalog_pracy"] = KATALOG_PRACY[args.strefa]
        return ToolResult(
            data=dane, summary=f"{system} gotowy ({wynik.get('start_s', '?')} s) — sesja z czystego wzorca"
        )
    if op == "koniec":
        wynik = _zapytaj(ctx, {**baza, "op": "koniec"})
        return ToolResult(data=wynik, summary="Sesja zakończona — maszyna i jej dane usunięte")
    if op == "przeslij":
        katalog = katalog_projektu(ctx, args.projekt)
        with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
            archiwum = Path(tmp) / "projekt.tar.gz"
            if args.sciezki:
                plikow, bajtow = spakuj_wybrane(katalog, args.sciezki, archiwum)
            else:
                plikow, bajtow = spakuj_projekt(katalog, archiwum)
            ctx.progress(f"Przesyłam {plikow} plików ({bajtow // 1024} KB)")
            wynik = _zapytaj(ctx, {**baza, "op": "przeslij", "zastap": args.zastap}, plik=archiwum)
        return ToolResult(
            data={**wynik, "pominiete_katalogi": [] if args.sciezki else list(POMIJANE)},
            summary=f"Przesłano {wynik.get('plikow')} plików do {KATALOG_PRACY[args.strefa]}",
        )
    if op == "przeslij_program":
        if not args.program.strip():
            raise ToolError("Podaj `program` (np. kod/bundletool albo nazwę polecenia).")
        wynik = _zapytaj(ctx, {**baza, "op": "przeslij-program", "program": args.program})
        miejsce = wynik.get("w_maszynie") or wynik.get("w_urzadzeniu")
        return ToolResult(data=wynik, summary=f"Program {wynik.get('program')} w maszynie: {miejsce}")
    if op == "polecenie":
        if not args.polecenie.strip():
            raise ToolError("Podaj `polecenie`.")
        wyjscie: list[str] = []
        wynik = _zapytaj(
            ctx,
            {
                **baza,
                "op": "polecenie",
                "polecenie": args.polecenie,
                "czas_s": args.czas_s,
                "pulpit": args.pulpit,
            },
            wyjscie=wyjscie,
        )
        tekst = "".join(wyjscie)
        dane: dict[str, Any] = {**wynik}
        if len(tekst) > MAX_WYJSCIE:
            dane["wyjscie"] = "…" + tekst[-MAX_WYJSCIE:]
            dane["wyjscie_skrocone"] = True
        else:
            dane["wyjscie"] = tekst
        projekt = _projekt_opcjonalny(ctx, args.projekt)
        if projekt is not None and tekst:
            zapis = _zapisz_w_projekcie(
                projekt,
                f"wyniki-{args.strefa}/dzienniki/polecenie-{time.strftime('%Y%m%d-%H%M%S')}.log",
                tekst.encode(),
            )
            if zapis:
                dane["dziennik_w_projekcie"] = zapis
        kod = wynik.get("kod")
        return ToolResult(
            data=dane,
            summary="Uruchomione na pulpicie" if args.pulpit else f"Polecenie zakończone, kod {kod}",
        )
    if op == "pobierz":
        if not args.sciezki:
            raise ToolError("Podaj `sciezki` wyników.")
        katalog = katalog_projektu(ctx, args.projekt)
        with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
            archiwum = Path(tmp) / "wyniki.tar.gz"
            with archiwum.open("wb") as plik:
                wynik = _zapytaj(ctx, {**baza, "op": "pobierz", "sciezki": args.sciezki}, cel_danych=plik)
            zapisane = rozpakuj_wyniki(archiwum, katalog / f"wyniki-{args.strefa}")
        return ToolResult(
            data={**wynik, "katalog_w_projekcie": f"wyniki-{args.strefa}", "pliki": zapisane[:200]},
            summary=f"Pobrano {len(zapisane)} plików do wyniki-{args.strefa}/",
        )
    if op == "ekran":
        return _ekran(ctx, args, baza, {})
    if op == "sterowanie":
        if not args.akcje:
            raise ToolError("Podaj `akcje` sterowania.")
        dane_wyniku = _zapytaj(ctx, {**baza, "op": "sterowanie", "akcje": args.akcje})
        time.sleep(0.7)
        return _ekran(ctx, args, baza, dane_wyniku)
    if op == "instaluj":
        if not args.plik.strip():
            raise ToolError("Podaj `plik` (.apk albo .aab z przesłanych).")
        wynik = _zapytaj(ctx, {**baza, "op": "instaluj", "plik": args.plik})
        return ToolResult(data=wynik, summary=f"Zainstalowano {wynik.get('pakiet') or args.plik}")
    if op == "uruchom":
        wynik = _zapytaj(ctx, {**baza, "op": "uruchom", "pakiet": args.pakiet, "aktywnosc": args.aktywnosc})
        time.sleep(1.5)
        return _ekran(ctx, args, baza, wynik)
    if op == "dziennik":
        wynik = _zapytaj(
            ctx, {**baza, "op": "dziennik", "pakiet": args.pakiet, "linie": args.linie, "filtr": args.filtr}
        )
        tekst = str(wynik.get("dziennik") or "")
        projekt = _projekt_opcjonalny(ctx, args.projekt)
        if projekt is not None and tekst:
            zapis = _zapisz_w_projekcie(
                projekt,
                f"wyniki-android/dzienniki/logcat-{time.strftime('%Y%m%d-%H%M%S')}.log",
                tekst.encode(),
            )
            wynik["dziennik_w_projekcie"] = zapis
        if len(tekst) > MAX_WYJSCIE:
            wynik["dziennik"] = "…" + tekst[-MAX_WYJSCIE:]
        return ToolResult(
            data=wynik,
            summary=f"logcat: {wynik.get('linii')} wierszy" + (", są awarie" if wynik.get("awarie") else ""),
        )
    if op == "ui":
        wynik = _zapytaj(ctx, {**baza, "op": "ui"})
        return ToolResult(data=wynik, summary=f"Drzewo interfejsu: {wynik.get('liczba')} elementów")
    raise ToolError(f"Nieznana operacja {op}.")


def _projekt_opcjonalny(ctx: ToolContext, nazwa: str) -> Path | None:
    try:
        return katalog_projektu(ctx, nazwa)
    except ToolError:
        return None


def _bez_sciezek(wynik: dict[str, Any]) -> dict[str, Any]:
    """Opis strefy dla modelu bez ścieżek serwera i bez cudzych identyfikatorów zadań."""
    czysty = {k: v for k, v in wynik.items() if k not in ("katalog", "migawki")}
    sesja = czysty.get("sesja")
    if isinstance(sesja, dict):
        czysty["sesja"] = {k: v for k, v in sesja.items() if k not in ("zadanie", "konto")}
    if isinstance(czysty.get("sesje"), list):
        czysty["sesje"] = [
            {k: v for k, v in s.items() if k not in ("zadanie", "konto")}
            for s in czysty["sesje"]
            if isinstance(s, dict)
        ]
    if isinstance(czysty.get("kolejka"), list):
        czysty["kolejka"] = len(czysty["kolejka"])
    return czysty
