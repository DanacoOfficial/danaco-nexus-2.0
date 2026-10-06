"""Przestrzenie projektów modułu Kod i bezpieczne ścieżki w nich.

Nazwa projektu jest unikalna w obrębie konta, nie całej instalacji. Układ katalogów:

* ``<code_dir>/<nazwa>`` – projekt, który pierwszy zajął tę nazwę (także wszystkie projekty
  sprzed wprowadzenia przestrzeni kont – nic się nie przenosi, więc sesje agenta i historia
  zostają na swoich ścieżkach); właściciela wskazuje wykaz ``.wlasciciele.json``;
* ``<code_dir>/.konta/<konto>/<nazwa>`` – projekt konta, które założyło nazwę już zajętą
  przez inne konto.

Funkcje z parametrem ``owner`` działają w przestrzeni konta. Bez ``owner`` zachowują się jak
dawniej (płaska przestrzeń), więc dotychczasowe wywołania nadal działają.
"""

from __future__ import annotations

import fcntl
import json
import os
import re
import tempfile
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from nexus_agent.config import Settings
from nexus_agent.db import ADMIN_OWNER

PROJECT_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
DRIVE = re.compile(r"[A-Za-z]:")
#: Wykaz właścicieli projektów. Katalog projektu nie ma pola konta, a projekt to miejsce,
#: w którym uruchamiają się programy — bez tego wykazu każda sesja sięgałaby do cudzego.
WLASCICIELE = ".wlasciciele.json"
#: Katalog projektów kont, których nazwa jest już zajęta w płaskiej przestrzeni.
KATALOG_KONT = ".konta"


class WorkspaceError(ValueError):
    """Niepoprawna nazwa projektu lub ścieżka spoza projektu."""

#: Zmienna środowiska serwera MCP z katalogiem roboczym sesji modułu Kod. Ustawia ją wyłącznie runner
#: (``mcp_config``, ``srodowisko_mcp``); narzędzie ``srodowisko`` bierze z niej projekt sesji.
ZMIENNA_KATALOG_PROJEKTU = "NEXUS_KATALOG_PROJEKTU"


def valid_project_name(name: str) -> bool:
    """Nazwa katalogu projektu: litery, cyfry, ``._-``, bez ``..`` i ukrytych katalogów."""
    return bool(PROJECT_NAME.fullmatch(name)) and ".." not in name


def project_dir(settings: Settings, name: str, owner: uuid.UUID | None = None) -> Path:
    """Katalog projektu (bez sprawdzania istnienia); błąd dla niepoprawnej nazwy.

    Bez ``owner`` – katalog w płaskiej przestrzeni (dawne zachowanie). Z ``owner`` – katalog,
    w którym projekt tego konta istnieje albo zostałby założony.
    """
    if not valid_project_name(name):
        raise WorkspaceError("Niepoprawna nazwa projektu (litery, cyfry, kropka, podkreślnik, myślnik).")
    if owner is None:
        return settings.code_dir / name
    istniejacy = _istniejacy_katalog(settings, name, owner)
    return istniejacy if istniejacy is not None else _katalog_nowego(settings, name, owner)


def existing_project(settings: Settings, name: str, owner: uuid.UUID | None = None) -> Path | None:
    """Katalog istniejącego projektu albo ``None`` (z ``owner`` – tylko projekt tego konta)."""
    try:
        path = project_dir(settings, name)
    except WorkspaceError:
        return None
    if owner is not None:
        return _istniejacy_katalog(settings, name, owner)
    return path if path.is_dir() and not path.is_symlink() else None


def _jest_katalogiem(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _katalog_konta(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    return settings.code_dir / KATALOG_KONT / str(owner) / name


def _wlasciciel_plaskiego(settings: Settings, name: str) -> uuid.UUID | None:
    """Właściciel projektu z płaskiej przestrzeni; ``None`` gdy nazwa jest tam wolna.

    Wpis w wykazie bez katalogu nic nie znaczy (katalog usunięto poza aplikacją). Katalog
    bez wpisu to projekt sprzed wykazu, czyli właściciela instalacji.
    """
    if not _jest_katalogiem(settings.code_dir / name):
        return None
    return wlasciciel_projektu(settings, name)


def _istniejacy_katalog(settings: Settings, name: str, owner: uuid.UUID) -> Path | None:
    plaski = settings.code_dir / name
    if _wlasciciel_plaskiego(settings, name) == owner:
        return plaski
    konto = _katalog_konta(settings, name, owner)
    return konto if _jest_katalogiem(konto) else None


def _katalog_nowego(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    """Gdzie założyć nowy projekt: płasko, gdy nazwa jest wolna, inaczej w katalogu konta."""
    if _wlasciciel_plaskiego(settings, name) is None and not (settings.code_dir / name).exists():
        return settings.code_dir / name
    return _katalog_konta(settings, name, owner)


def klucz_projektu(settings: Settings, katalog: Path) -> str:
    """Nazwa do kluczowania danych roboczych projektu; różni projekty o tej samej nazwie.

    Klucz projektu z katalogu konta zawiera „@”, którego nie dopuszcza ``PROJECT_NAME`` – projekt
    z płaskiej przestrzeni nie może więc nazwać się tak jak klucz cudzego projektu.
    """
    try:
        wzgledna = katalog.resolve().relative_to((settings.code_dir / KATALOG_KONT).resolve())
    except ValueError:
        return katalog.name
    return "@".join(wzgledna.parts)


class WykazNieczytelny(WorkspaceError):
    """Wykaz właścicieli istnieje, ale nie da się go odczytać.

    To nie jest to samo, co brak wykazu. Pusty wykaz znaczy „wszystko należy do właściciela
    instalacji” — gdyby uszkodzony plik dawał ten sam wynik, jedna nieudana zapisana bajtem
    operacja przepisałaby projekty wszystkich kont na administratora. Lepiej odmówić obsługi
    niż po cichu zmienić właściciela.
    """


def _wykaz(settings: Settings) -> dict[str, str]:
    """Zawartość wykazu właścicieli. Brak pliku = pusty wykaz; plik nieczytelny = wyjątek."""
    plik = settings.code_dir / WLASCICIELE
    try:
        tresc = plik.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as blad:
        raise WykazNieczytelny("Nie udało się odczytać wykazu właścicieli projektów.") from blad
    try:
        dane = json.loads(tresc)
    except json.JSONDecodeError as blad:
        raise WykazNieczytelny("Wykaz właścicieli projektów jest uszkodzony.") from blad
    if not isinstance(dane, dict):
        raise WykazNieczytelny("Wykaz właścicieli projektów ma nieoczekiwaną postać.")
    return {str(klucz): str(wartosc) for klucz, wartosc in dane.items()}


@contextmanager
def _pod_blokada(settings: Settings) -> Iterator[None]:
    """Wyłączny dostęp do wykazu na czas odczytu-zmiany-zapisu.

    Bez tego dwa konta zakładające projekt w tej samej chwili czytają ten sam wykaz
    i drugi zapis kasuje pierwszy — projekt zostaje bez właściciela, czyli trafia do
    właściciela instalacji.
    """
    settings.code_dir.mkdir(parents=True, exist_ok=True)
    zamek = settings.code_dir / ".wlasciciele.lock"
    with zamek.open("a+") as uchwyt:
        fcntl.flock(uchwyt, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(uchwyt, fcntl.LOCK_UN)


def _zapisz_wykaz(settings: Settings, wykaz: dict[str, str]) -> None:
    """Zapisuje wykaz w całości (podmiana pliku, więc odczyt nigdy nie widzi połowy)."""
    settings.code_dir.mkdir(parents=True, exist_ok=True)
    uchwyt, tymczasowy = tempfile.mkstemp(dir=settings.code_dir, prefix=".wlasciciele-")
    try:
        with os.fdopen(uchwyt, "w", encoding="utf-8") as plik:
            json.dump(wykaz, plik, ensure_ascii=False, indent=1)
        os.replace(tymczasowy, settings.code_dir / WLASCICIELE)
    except BaseException:
        Path(tymczasowy).unlink(missing_ok=True)
        raise


def wlasciciel_projektu(settings: Settings, name: str) -> uuid.UUID:
    """Konto, do którego należy projekt z płaskiej przestrzeni.

    Projekty sprzed wykazu należą do właściciela instalacji. Projekty z katalogów kont
    (``.konta/<konto>/…``) ma zawsze to konto – wyznacza je ścieżka, nie wykaz.
    """
    zapis = _wykaz(settings).get(name, "")
    try:
        return uuid.UUID(zapis)
    except ValueError:
        return ADMIN_OWNER


def przypisz_projekt(settings: Settings, name: str, owner: uuid.UUID) -> None:
    """Zapisuje konto zakładające projekt (pod blokadą, bo to odczyt-zmiana-zapis).

    Wpis dotyczy płaskiej przestrzeni; projekt w katalogu konta wykazu nie potrzebuje.
    """
    if _jest_katalogiem(_katalog_konta(settings, name, owner)):
        return
    with _pod_blokada(settings):
        wykaz = _wykaz(settings)
        wykaz[name] = str(owner)
        _zapisz_wykaz(settings, wykaz)


def zarezerwuj_projekt(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    """Zajmuje nazwę i zakłada pusty katalog projektu konta (pod blokadą wykazu).

    Nazwa zajęta w tym koncie – ``WorkspaceError``. Nazwa zajęta przez *inne* konto nie jest
    przeszkodą: projekt trafia do katalogu konta. Wpis w wykazie powstaje razem z katalogiem,
    więc równoległe zakładanie tej samej nazwy przez dwa konta nie miesza właścicieli.
    """
    if not valid_project_name(name):
        raise WorkspaceError("Niepoprawna nazwa projektu (litery, cyfry, kropka, podkreślnik, myślnik).")
    with _pod_blokada(settings):
        if _istniejacy_katalog(settings, name, owner) is not None:
            raise WorkspaceError("Ta nazwa jest zajęta. Wybierz inną nazwę projektu.")
        katalog = _katalog_nowego(settings, name, owner)
        plaski = katalog == settings.code_dir / name
        katalog.parent.mkdir(parents=True, exist_ok=True)
        try:
            katalog.mkdir()
        except FileExistsError:
            raise WorkspaceError("Ta nazwa jest zajęta. Wybierz inną nazwę projektu.") from None
        if plaski:
            wykaz = _wykaz(settings)
            wykaz[name] = str(owner)
            _zapisz_wykaz(settings, wykaz)
    return katalog


def zapomnij_projekt(settings: Settings, name: str, owner: uuid.UUID | None = None) -> None:
    """Usuwa wpis skasowanego projektu, aby nazwa dała się założyć na nowo.

    Z ``owner`` wpis znika tylko wtedy, gdy należy do tego konta – skasowanie projektu w katalogu
    konta nie może odebrać nazwy komuś innemu.
    """
    with _pod_blokada(settings):
        wykaz = _wykaz(settings)
        zapis = wykaz.get(name)
        if zapis is not None and (owner is None or zapis == str(owner)):
            del wykaz[name]
            _zapisz_wykaz(settings, wykaz)
        if owner is not None:
            try:  # pusty katalog konta nie ma po co zostawać
                (settings.code_dir / KATALOG_KONT / str(owner)).rmdir()
            except OSError:
                pass


def projekt_konta(settings: Settings, name: str, owner: uuid.UUID) -> Path | None:
    """Katalog projektu należącego do ``owner``; cudzy projekt jest jak nieistniejący."""
    if not valid_project_name(name):
        return None
    return _istniejacy_katalog(settings, name, owner)


def projekty_konta(settings: Settings, owner: uuid.UUID) -> list[Path]:
    """Katalogi projektów należących do konta (bez katalogów ukrytych i dowiązań)."""
    root = settings.code_dir
    if not root.is_dir():
        return []
    wynik = [
        path
        for path in root.iterdir()
        if _jest_katalogiem(path)
        and not path.name.startswith(".")
        and _wlasciciel_plaskiego(settings, path.name) == owner
    ]
    konto = root / KATALOG_KONT / str(owner)
    if konto.is_dir() and not konto.is_symlink():
        wynik += [
            path for path in konto.iterdir() if _jest_katalogiem(path) and valid_project_name(path.name)
        ]
    return wynik


def safe_path(root: Path, relative: str) -> Path:
    """Ścieżka wewnątrz projektu; odrzuca ścieżki bezwzględne, ``..`` i dowiązania na zewnątrz."""
    relative = (relative or "").replace("\\", "/").rstrip("/")
    if "\x00" in relative:
        raise WorkspaceError("Niepoprawna ścieżka.")
    candidate = Path(relative)
    if (
        relative.startswith("/")
        or DRIVE.match(relative)
        or candidate.is_absolute()
        or any(part == ".." for part in candidate.parts)
    ):
        raise WorkspaceError("Ścieżka musi leżeć wewnątrz projektu.")
    base = root.resolve()
    resolved = (base / candidate).resolve()
    if resolved != base and not resolved.is_relative_to(base):
        raise WorkspaceError("Ścieżka musi leżeć wewnątrz projektu.")
    return resolved
