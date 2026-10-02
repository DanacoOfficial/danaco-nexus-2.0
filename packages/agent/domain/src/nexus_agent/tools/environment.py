"""Strefy środowisk: prawdziwy Windows (i kolejne systemy) do budowy i testów aplikacji.

Maszyny stoją poza Nexusem: usługa ``danaco-srodowiska`` (konto techniczne z dostępem do Dockera
i KVM) trzyma jedną maszynę na strefę, kolejkę zadań i sesje jednorazowe — każda sesja startuje
z czystego obrazu wzorcowego na warstwie różnicowej, a po końcu sesji warstwa i katalog wymiany
znikają. Nexus łączy się z usługą gniazdem uniksowym (``Settings.srodowiska_gniazdo``) z serwera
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
import time
from pathlib import Path, PurePosixPath
from typing import Any, Literal

from PIL import Image
from pydantic import Field

from nexus.agent.przestrzenie import ZMIENNA_KATALOG_PROJEKTU, projekt_konta
from nexus.tools.base import ToolContext, ToolError, ToolInput, ToolResult, image_preview, registry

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
        sciezka = ctx.settings.srodowiska_gniazdo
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
                "Usługa stref środowisk nie odpowiada — powiedz użytkownikowi, że maszyna Windows jest "
                "chwilowo niedostępna po stronie serwera (to awaria, a nie brak Windows)."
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


class SrodowiskoInput(ToolInput):
    operacja: Literal[
        "stan", "start", "przeslij", "polecenie", "pobierz", "ekran", "sterowanie", "koniec"
    ] = Field(
        description="stan — strefa, sesja, kolejka; start — sesja z czystego Windows "
        "(czeka w kolejce, gdy zajęte); "
        "przeslij — projekt do C:\\praca; polecenie — PowerShell w C:\\praca; pobierz — wyniki do "
        "wyniki-windows/ w projekcie; ekran — zrzut ekranu; sterowanie — mysz i klawiatura; "
        "koniec — maszyna i wszystko w niej znika (zawsze na końcu pracy)."
    )
    strefa: Literal["windows"] = Field("windows", description="Strefa (system). Teraz: windows.")
    projekt: str = Field(
        "",
        description="Nazwa projektu z modułu Kod (przeslij, pobierz). "
        "W sesji Kod pomiń — to bieżący projekt.",
    )
    polecenie: str = Field(
        "",
        description="Polecenie albo skrypt PowerShell (operacja polecenie), wykonywany w C:\\praca, np. "
        '"dotnet build -c Release" albo "flutter build windows". Kod wyjścia programu wraca w wyniku.',
    )
    czas_s: int = Field(1800, ge=10, le=7200, description="Limit czasu polecenia w sekundach (do 7200).")
    pulpit: bool = Field(
        False,
        description="true = uruchom w sesji pulpitu (program z oknem do testu interfejsu); wraca od razu, "
        "wyjście programu w .srodowisko\\<nazwa>.log w C:\\praca.",
    )
    sciezki: list[str] = Field(
        default_factory=list,
        description="Ścieżki wyników względem C:\\praca (operacja pobierz), z * w nazwie, np. "
        '["bin/Release/net10.0/publish", "build/windows/x64/runner/Release", "*.msi", "TestResults"].',
    )
    zastap: bool = Field(
        False, description="przeslij: true = C:\\praca staje się dokładną kopią projektu (usuwa resztę)."
    )
    akcje: list[dict[str, Any]] = Field(
        default_factory=list,
        description='sterowanie: lista akcji po kolei: {"klik": [x, y]}, {"podwojny": [x, y]}, '
        '{"prawy": [x, y]}, '
        '{"ruch": [x, y]}, {"pisz": "tekst"} (tylko ASCII), {"wklej": "dowolny tekst"} (przez schowek), '
        '{"klawisz": "enter"|"tab"|"ctrl-a"|"alt-f4"…}, {"czekaj": 1.5}. Po akcjach wraca zrzut ekranu.',
    )
    czekaj_s: int = Field(
        900, ge=0, le=3600, description="start: ile czekać w kolejce, gdy strefę ma inne zadanie."
    )


OPIS = """Prawdziwy Windows 11 do budowy i testów aplikacji desktopowych (strefa windows): .NET 8/10
(konsola, WPF, WinForms, WinUI 3, MAUI-Windows), Node LTS (Electron, NSIS), Python 3.13, Rust (stable,
zestaw GNU), Flutter (stable), git, WiX 5 (MSI), NSIS. Windows jest dostępny — nigdy nie mów, że brak
środowiska Windows. Kolejność: start → przeslij (projekt do C:\\praca) → polecenie (PowerShell: budowa,
testy, uruchomienie; wyjście i kod wracają) → pobierz (exe, msi, msix, logi testów do wyniki-windows/
w projekcie) → ekran / sterowanie (test interfejsu: program z oknem przez polecenie z pulpit=true,
potem zrzut, klik, wpisywanie) → koniec. Każda sesja startuje z czystego Windows (ok. 15 s) i po
końcu znika cała — czego nie pobierzesz, przepada. Maszyna jest jedna: gdy pracuje inne zadanie,
start czeka w kolejce. Bez Visual Studio Build Tools (MSVC): Flutter-Windows, Tauri i C++ wymagają
decyzji licencyjnej właściciela — Rust buduje zestawem GNU, a Go/Rust możesz też skompilować na serwerze
(cross-kompilacja) i tylko przetestować tutaj."""


@registry.register("srodowisko", OPIS, SrodowiskoInput)
def srodowisko(ctx: ToolContext, args: SrodowiskoInput) -> ToolResult:
    if ctx.gosc:
        raise ToolError("Maszyna Windows jest dostępna w planach z subskrypcją, nie na koncie próbnym.")
    baza = {"strefa": args.strefa}
    op = args.operacja
    if op == "stan":
        wynik = _zapytaj(ctx, {**baza, "op": "stan"})
        return ToolResult(
            data=_bez_sciezek(wynik), summary=f"Strefa {args.strefa}: maszyna {wynik.get('maszyna')}"
        )
    if op == "start":
        wynik = _zapytaj(ctx, {**baza, "op": "start", "czekaj_s": args.czekaj_s})
        return ToolResult(
            data={**_bez_sciezek(wynik), "katalog_pracy": "C:\\praca"},
            summary=f"Windows gotowy ({wynik.get('start_s', '?')} s) — sesja z czystego wzorca",
        )
    if op == "koniec":
        wynik = _zapytaj(ctx, {**baza, "op": "koniec"})
        return ToolResult(data=wynik, summary="Sesja zakończona — maszyna i jej dane usunięte")
    if op == "przeslij":
        katalog = katalog_projektu(ctx, args.projekt)
        with tempfile.TemporaryDirectory(dir=ctx.work_dir) as tmp:
            archiwum = Path(tmp) / "projekt.tar.gz"
            plikow, bajtow = spakuj_projekt(katalog, archiwum)
            ctx.progress(f"Przesyłam {plikow} plików ({bajtow // 1024} KB)")
            wynik = _zapytaj(ctx, {**baza, "op": "przeslij", "zastap": args.zastap}, plik=archiwum)
        return ToolResult(
            data={**wynik, "pominiete_katalogi": list(POMIJANE)},
            summary=f"Projekt w C:\\praca ({wynik.get('plikow')} plików)",
        )
    if op == "polecenie":
        if not args.polecenie.strip():
            raise ToolError("Podaj `polecenie` (PowerShell).")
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
            raise ToolError("Podaj `sciezki` wyników względem C:\\praca.")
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
    if op in ("ekran", "sterowanie"):
        dane_wyniku: dict[str, Any] = {}
        if op == "sterowanie":
            if not args.akcje:
                raise ToolError("Podaj `akcje` sterowania.")
            dane_wyniku = _zapytaj(ctx, {**baza, "op": "sterowanie", "akcje": args.akcje})
            time.sleep(0.7)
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
            summary=f"Zrzut ekranu Windows {szerokosc}×{wysokosc}",
            images=[podglad],
        )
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
        czysty["sesja"] = {k: v for k, v in sesja.items() if k != "zadanie"}
    if isinstance(czysty.get("kolejka"), list):
        czysty["kolejka"] = len(czysty["kolejka"])
    return czysty
