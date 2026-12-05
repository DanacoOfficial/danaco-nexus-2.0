# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/code_workspaces.py
# Responsibility:   Implements code_workspaces.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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
#: Stała wskazuje wykaz właścicieli projektów. Katalog projektu nie ma pola konta, a projekt to
#: miejsce,
#: w którym uruchamiają się programy — bez tego wykazu każda sesja sięgałaby do cudzego.
OWNERS = ".wlasciciele.json"
#: Katalog projektów kont, których nazwa jest już zajęta w płaskiej przestrzeni.
ACCOUNTS_DIR = ".konta"


class WorkspaceError(ValueError):
    """Wyjątek oznacza niepoprawną nazwę projektu lub ścieżkę spoza projektu."""


#: Stała zawiera nazwę zmiennej środowiska serwera MCP z katalogiem roboczym sesji modułu Kod.
#: Ustawia ją wyłącznie
#: runner
#: (``mcp_config``, ``srodowisko_mcp``); narzędzie ``srodowisko`` bierze z niej projekt sesji.
PROJECT_DIRECTORY_VARIABLE = "DANACO_NEXUS_2_PROJECT_DIRECTORY"


def valid_project_name(name: str) -> bool:
    """Funkcja sprawdza nazwę katalogu projektu: litery, cyfry, ``._-``, bez ``..`` i ukrytych
    katalogów."""
    return bool(PROJECT_NAME.fullmatch(name)) and ".." not in name


def project_dir(settings: Settings, name: str, owner: uuid.UUID | None = None) -> Path:
    """Funkcja zwraca katalog projektu (bez sprawdzania istnienia); dla niepoprawnej nazwy zgłasza
    błąd.

    Bez ``owner`` funkcja zwraca katalog w płaskiej przestrzeni (dawne zachowanie). Z ``owner``
    funkcja zwraca katalog, w którym projekt tego konta istnieje albo zostałby założony.
    """
    if not valid_project_name(name):
        raise WorkspaceError(
            "Niepoprawna nazwa projektu (litery, cyfry, kropka, podkreślnik, myślnik)."
        )
    if owner is None:
        return settings.code_dir / name
    existing = _existing_directory(settings, name, owner)
    return existing if existing is not None else _new_directory(settings, name, owner)


def existing_project(settings: Settings, name: str, owner: uuid.UUID | None = None) -> Path | None:
    """Funkcja zwraca katalog istniejącego projektu albo ``None`` (z ``owner`` – tylko projekt tego
    konta)."""
    try:
        path = project_dir(settings, name)
    except WorkspaceError:
        return None
    if owner is not None:
        return _existing_directory(settings, name, owner)
    return path if path.is_dir() and not path.is_symlink() else None


def _is_directory(path: Path) -> bool:
    return path.is_dir() and not path.is_symlink()


def _account_directory(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    return settings.code_dir / ACCOUNTS_DIR / str(owner) / name


def _flat_owner(settings: Settings, name: str) -> uuid.UUID | None:
    """Właściciel projektu z płaskiej przestrzeni; ``None`` gdy nazwa jest tam wolna.

    Wpis w wykazie bez katalogu nic nie znaczy (katalog usunięto poza aplikacją). Katalog
    bez wpisu to projekt sprzed wykazu, czyli właściciela instalacji.
    """
    if not _is_directory(settings.code_dir / name):
        return None
    return project_owner(settings, name)


def _existing_directory(settings: Settings, name: str, owner: uuid.UUID) -> Path | None:
    flat = settings.code_dir / name
    if _flat_owner(settings, name) == owner:
        return flat
    account = _account_directory(settings, name, owner)
    return account if _is_directory(account) else None


def _new_directory(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    """Gdzie założyć nowy projekt: płasko, gdy nazwa jest wolna, inaczej w katalogu konta."""
    if _flat_owner(settings, name) is None and not (settings.code_dir / name).exists():
        return settings.code_dir / name
    return _account_directory(settings, name, owner)


def project_key(settings: Settings, directory: Path) -> str:
    """Nazwa do kluczowania danych roboczych projektu; różni projekty o tej samej nazwie.

    Klucz projektu z katalogu konta zawiera „@”, którego nie dopuszcza ``PROJECT_NAME`` – projekt
    z płaskiej przestrzeni nie może więc nazwać się tak jak klucz cudzego projektu.
    """
    try:
        relative = directory.resolve().relative_to((settings.code_dir / ACCOUNTS_DIR).resolve())
    except ValueError:
        return directory.name
    return "@".join(relative.parts)


class UnreadableList(WorkspaceError):
    """Wykaz właścicieli istnieje, ale nie da się go odczytać.

    To nie jest to samo, co brak wykazu. Pusty wykaz znaczy „wszystko należy do właściciela
    instalacji” — gdyby uszkodzony plik dawał ten sam wynik, jedna nieudana zapisana bajtem
    operacja przepisałaby projekty wszystkich kont na administratora. Lepiej jest odmówić obsługi
    niż po cichu zmienić właściciela.
    """


def _list(settings: Settings) -> dict[str, str]:
    """Funkcja zwraca zawartość wykazu właścicieli. Brak pliku oznacza pusty wykaz; plik nieczytelny
    oznacza wyjątek."""
    file = settings.code_dir / OWNERS
    try:
        content = file.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {}
    except OSError as error:
        raise UnreadableList("Nie udało się odczytać wykazu właścicieli projektów.") from error
    try:
        data = json.loads(content)
    except json.JSONDecodeError as error:
        raise UnreadableList("Wykaz właścicieli projektów jest uszkodzony.") from error
    if not isinstance(data, dict):
        raise UnreadableList("Wykaz właścicieli projektów ma nieoczekiwaną postać.")
    return {str(key): str(value) for key, value in data.items()}


@contextmanager
def _under_lock(settings: Settings) -> Iterator[None]:
    """Funkcja zapewnia wyłączny dostęp do wykazu na czas odczytu-zmiany-zapisu.

    Bez tego dwa konta zakładające projekt w tej samej chwili czytają ten sam wykaz
    i drugi zapis kasuje pierwszy — projekt zostaje bez właściciela, czyli trafia do
    właściciela instalacji.
    """
    settings.code_dir.mkdir(parents=True, exist_ok=True)
    lock = settings.code_dir / ".wlasciciele.lock"
    with lock.open("a+") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _save_list(settings: Settings, list_: dict[str, str]) -> None:
    """Zapisuje wykaz w całości (podmiana pliku, więc odczyt nigdy nie widzi połowy)."""
    settings.code_dir.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=settings.code_dir, prefix=".wlasciciele-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(list_, file, ensure_ascii=False, indent=1)
        os.replace(temporary, settings.code_dir / OWNERS)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def project_owner(settings: Settings, name: str) -> uuid.UUID:
    """Konto, do którego należy projekt z płaskiej przestrzeni.

    Projekty sprzed wykazu należą do właściciela instalacji. Projekty z katalogów kont
    (``.konta/<konto>/…``) ma zawsze to konto – wyznacza je ścieżka, nie wykaz.
    """
    write = _list(settings).get(name, "")
    try:
        return uuid.UUID(write)
    except ValueError:
        return ADMIN_OWNER


def assign_project(settings: Settings, name: str, owner: uuid.UUID) -> None:
    """Zapisuje konto zakładające projekt (pod blokadą, bo to odczyt-zmiana-zapis).

    Wpis dotyczy płaskiej przestrzeni; projekt w katalogu konta wykazu nie potrzebuje.
    """
    if _is_directory(_account_directory(settings, name, owner)):
        return
    with _under_lock(settings):
        list_ = _list(settings)
        list_[name] = str(owner)
        _save_list(settings, list_)


def reserve_project(settings: Settings, name: str, owner: uuid.UUID) -> Path:
    """Zajmuje nazwę i zakłada pusty katalog projektu konta (pod blokadą wykazu).

    Gdy nazwa jest zajęta w tym koncie, funkcja zgłasza ``WorkspaceError``. Nazwa zajęta przez
    *inne* konto nie jest
    przeszkodą: projekt trafia do katalogu konta. Wpis w wykazie powstaje razem z katalogiem,
    więc równoległe zakładanie tej samej nazwy przez dwa konta nie miesza właścicieli.
    """
    if not valid_project_name(name):
        raise WorkspaceError(
            "Niepoprawna nazwa projektu (litery, cyfry, kropka, podkreślnik, myślnik)."
        )
    with _under_lock(settings):
        if _existing_directory(settings, name, owner) is not None:
            raise WorkspaceError("Ta nazwa jest zajęta. Wybierz inną nazwę projektu.")
        directory = _new_directory(settings, name, owner)
        flat = directory == settings.code_dir / name
        directory.parent.mkdir(parents=True, exist_ok=True)
        try:
            directory.mkdir()
        except FileExistsError:
            raise WorkspaceError("Ta nazwa jest zajęta. Wybierz inną nazwę projektu.") from None
        if flat:
            list_ = _list(settings)
            list_[name] = str(owner)
            _save_list(settings, list_)
    return directory


def forget_project(settings: Settings, name: str, owner: uuid.UUID | None = None) -> None:
    """Usuwa wpis skasowanego projektu, aby nazwa dała się założyć na nowo.

    Z ``owner`` wpis znika tylko wtedy, gdy należy do tego konta – skasowanie projektu w katalogu
    konta nie może odebrać nazwy komuś innemu.
    """
    with _under_lock(settings):
        list_ = _list(settings)
        write = list_.get(name)
        if write is not None and (owner is None or write == str(owner)):
            del list_[name]
            _save_list(settings, list_)
        if owner is not None:
            try:  # Pusty katalog konta nie ma po co zostawać.
                (settings.code_dir / ACCOUNTS_DIR / str(owner)).rmdir()
            except OSError:
                pass


def account_project(settings: Settings, name: str, owner: uuid.UUID) -> Path | None:
    """Katalog projektu należącego do ``owner``; cudzy projekt jest jak nieistniejący."""
    if not valid_project_name(name):
        return None
    return _existing_directory(settings, name, owner)


def account_projects(settings: Settings, owner: uuid.UUID) -> list[Path]:
    """Funkcja zwraca katalogi projektów należących do konta (bez katalogów ukrytych i dowiązań)."""
    root = settings.code_dir
    if not root.is_dir():
        return []
    result = [
        path
        for path in root.iterdir()
        if _is_directory(path)
        and not path.name.startswith(".")
        and _flat_owner(settings, path.name) == owner
    ]
    account = root / ACCOUNTS_DIR / str(owner)
    if account.is_dir() and not account.is_symlink():
        result += [
            path
            for path in account.iterdir()
            if _is_directory(path) and valid_project_name(path.name)
        ]
    return result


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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
