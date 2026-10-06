"""Sesje Kodu w jednym projekcie: wspólne drzewo z blokadą albo osobne drzewo robocze (karta 7.6).

Dwie sesje agenta w tym samym katalogu nadpisywałyby sobie pliki, więc użytkownik wybiera przy
zakładaniu drugiej sesji jeden z dwóch trybów (decyzja 2.2):

* ``wspolne`` – „jedna sesja na jednej gałęzi”: wszystkie sesje pracują w katalogu projektu,
  a zapis jest zablokowany, dopóki trwa przebieg innej sesji (``blokujaca_sesja``);
* ``drzewo`` – „nowe drzewo robocze”: sesja dostaje ``git worktree`` w ``<projekt>/.nexus-sesje/<id>``
  i gałąź ``nexus/sesja-<skrót>``; wynik wraca do gałęzi projektu przez ``scal``.

Metadane rozmowy (``Conversation.meta``): ``tryb``, ``galaz``, ``galaz_bazowa`` i ``drzewo`` –
ścieżka drzewa *względna* wobec katalogu projektu (serwer nie wystawia klientowi swoich ścieżek).
"""

from __future__ import annotations

import asyncio
import os
import shutil
import uuid
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sqlalchemy import select

from nexus_agent.engine.code_workspaces import WorkspaceError, safe_path
from nexus_agent.config import Settings
from nexus_agent.db import Conversation, Database, Run

KATALOG_SESJI = ".nexus-sesje"
PREFIKS_GALEZI = "nexus/sesja-"
TRYBY = ("wspolne", "drzewo")
ACTIVE_STATUSES = ("queued", "running")
LIMIT_CZASU_GITA_S = 60

#: Git w projekcie, w którym agent ma prawo zapisu, nie może uruchamiać jego haków i pomocników:
#: to kod napisany przez sesję, a scalanie i tworzenie drzew wykonuje serwer poza piaskownicą.
BEZPIECZNY_GIT = (
    "-c",
    "core.quotepath=off",
    "-c",
    "core.hooksPath=/dev/null",
    "-c",
    "core.fsmonitor=false",
    "-c",
    "commit.gpgsign=false",
)

_zamki: dict[str, asyncio.Lock] = {}


class SesjaError(ValueError):
    """Operacja na sesji Kodu niemożliwa; komunikat jest po polsku i trafia do klienta."""


def zamek_projektu(root: Path) -> asyncio.Lock:
    """Jeden zamek na projekt: równoległe ``worktree add`` i ``merge`` zderzałyby się na ``index.lock``."""
    return _zamki.setdefault(str(root.resolve()), asyncio.Lock())


def galaz_sesji(identyfikator: uuid.UUID) -> str:
    return f"{PREFIKS_GALEZI}{identyfikator.hex[:8]}"


def drzewo_sesji(identyfikator: uuid.UUID) -> str:
    """Ścieżka drzewa sesji względem katalogu projektu."""
    return f"{KATALOG_SESJI}/{identyfikator}"


def sciezka_drzewa(root: Path, meta: Mapping[str, Any] | None) -> Path | None:
    """Katalog drzewa roboczego sesji z metadanych rozmowy; ``None`` dla sesji we wspólnym drzewie.

    Ścieżka idzie przez ``safe_path`` i musi leżeć w ``.nexus-sesje`` – uszkodzone albo podmienione
    metadane nie wskażą agentowi katalogu spoza projektu.
    """
    wzgledna = str((meta or {}).get("drzewo") or "")
    if not wzgledna:
        return None
    if not wzgledna.startswith(f"{KATALOG_SESJI}/"):
        raise SesjaError("Metadane sesji wskazują niepoprawne drzewo robocze.")
    try:
        cel = safe_path(root, wzgledna)
    except WorkspaceError as blad:
        raise SesjaError("Metadane sesji wskazują niepoprawne drzewo robocze.") from blad
    if not cel.is_dir():
        raise SesjaError("Drzewo robocze tej sesji nie istnieje. Załóż nową sesję.")
    return cel


def srodowisko_gita(settings: Settings) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "",
            "SSH_ASKPASS": "",
            "GIT_AUTHOR_NAME": settings.code_git_name,
            "GIT_AUTHOR_EMAIL": settings.code_git_email,
            "GIT_COMMITTER_NAME": settings.code_git_name,
            "GIT_COMMITTER_EMAIL": settings.code_git_email,
            "LC_ALL": "C.UTF-8",
        }
    )
    return env


async def git(settings: Settings, cwd: Path, *argumenty: str) -> tuple[int, str, str]:
    """Git bez powłoki i bez haków; zwraca kod wyjścia, stdout i stderr."""
    proces = await asyncio.create_subprocess_exec(
        "git",
        *BEZPIECZNY_GIT,
        *argumenty,
        cwd=cwd,
        env=srodowisko_gita(settings),
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        wyjscie, bledy = await asyncio.wait_for(proces.communicate(), LIMIT_CZASU_GITA_S)
    except TimeoutError:
        proces.kill()
        await proces.wait()
        raise SesjaError("Polecenie git przekroczyło limit czasu.") from None
    return (
        proces.returncode or 0,
        wyjscie.decode("utf-8", "replace"),
        bledy.decode("utf-8", "replace").strip(),
    )


async def galaz_projektu(settings: Settings, root: Path) -> str:
    """Bieżąca gałąź katalogu projektu; błąd, gdy projekt nie ma gałęzi z commitem."""
    if not (root / ".git").is_dir():
        raise SesjaError("Projekt nie ma repozytorium git – osobne drzewo robocze wymaga git.")
    kod, wyjscie, _ = await git(settings, root, "symbolic-ref", "--short", "-q", "HEAD")
    galaz = wyjscie.strip()
    if kod != 0 or not galaz:
        raise SesjaError("Projekt nie jest na żadnej gałęzi – przełącz się na gałąź i spróbuj ponownie.")
    kod, _, _ = await git(settings, root, "rev-parse", "--verify", "-q", "HEAD")
    if kod != 0:
        raise SesjaError("Projekt nie ma jeszcze żadnego commitu – zatwierdź zmiany i spróbuj ponownie.")
    return galaz


def _wyklucz_katalog_sesji(root: Path) -> None:
    """Dopisuje ``.nexus-sesje/`` do lokalnych wykluczeń repozytorium (poza historią i ``git status``)."""
    plik = root / ".git" / "info" / "exclude"
    plik.parent.mkdir(parents=True, exist_ok=True)
    tresc = plik.read_text(encoding="utf-8") if plik.is_file() else ""
    wpis = f"{KATALOG_SESJI}/"
    if wpis not in tresc.splitlines():
        plik.write_text(
            tresc + ("" if not tresc or tresc.endswith("\n") else "\n") + wpis + "\n", encoding="utf-8"
        )


async def utworz_drzewo(settings: Settings, root: Path, identyfikator: uuid.UUID) -> dict[str, str]:
    """``git worktree add`` z nową gałęzią sesji, startującą z bieżącego commitu projektu.

    Zmiany niezatwierdzone we wspólnym drzewie nie wchodzą do nowego drzewa – zaczyna ono od
    ostatniego commitu gałęzi projektu.
    """
    async with zamek_projektu(root):
        baza = await galaz_projektu(settings, root)
        await asyncio.to_thread(_wyklucz_katalog_sesji, root)
        galaz = galaz_sesji(identyfikator)
        wzgledna = drzewo_sesji(identyfikator)
        (root / KATALOG_SESJI).mkdir(exist_ok=True)
        kod, _, blad = await git(settings, root, "worktree", "add", "-b", galaz, wzgledna, "HEAD")
        if kod != 0:
            raise SesjaError(f"Nie udało się założyć drzewa roboczego: {blad[-200:] or 'błąd git'}")
    return {"galaz": galaz, "drzewo": wzgledna, "galaz_bazowa": baza}


async def usun_drzewo(settings: Settings, root: Path, meta: Mapping[str, Any] | None) -> None:
    """Usuwa drzewo robocze sesji i jej gałąź; brak drzewa albo gałęzi nie jest błędem."""
    wzgledna = str((meta or {}).get("drzewo") or "")
    galaz = str((meta or {}).get("galaz") or "")
    if not wzgledna.startswith(f"{KATALOG_SESJI}/") or not root.is_dir():
        return
    async with zamek_projektu(root):
        try:
            cel = safe_path(root, wzgledna)
        except WorkspaceError:
            return
        if (root / ".git").is_dir():
            await git(settings, root, "worktree", "remove", "--force", str(cel))
        if cel.exists():
            await asyncio.to_thread(shutil.rmtree, cel, True)
        if (root / ".git").is_dir():
            await git(settings, root, "worktree", "prune")
            if galaz.startswith(PREFIKS_GALEZI):
                await git(settings, root, "branch", "-D", galaz)


async def scal(settings: Settings, root: Path, meta: Mapping[str, Any], tytul: str) -> dict[str, Any]:
    """Scala gałąź sesji do gałęzi projektu (``merge --no-ff``); przy konflikcie przerywa i podaje pliki.

    Niezatwierdzone zmiany w drzewie sesji są najpierw zatwierdzane, żeby scalenie objęło
    wszystko, co sesja zrobiła.
    """
    cel = sciezka_drzewa(root, meta)
    galaz = str(meta.get("galaz") or "")
    if cel is None or not galaz.startswith(PREFIKS_GALEZI):
        raise SesjaError("Ta sesja pracuje we wspólnym drzewie – nie ma czego scalać.")
    async with zamek_projektu(root):
        baza = await galaz_projektu(settings, root)
        oczekiwana = str(meta.get("galaz_bazowa") or baza)
        if baza != oczekiwana:
            raise SesjaError(
                f"Projekt jest teraz na gałęzi „{baza}”, a sesja została założona z „{oczekiwana}”. "
                f"Przełącz projekt na „{oczekiwana}” i spróbuj ponownie."
            )
        _, stan, _ = await git(settings, cel, "status", "--porcelain")
        if stan.strip():
            await git(settings, cel, "add", "-A")
            kod, _, blad = await git(settings, cel, "commit", "-q", "-m", f"Zmiany sesji „{tytul}”")
            if kod != 0:
                raise SesjaError(f"Nie udało się zatwierdzić zmian sesji: {blad[-200:] or 'błąd git'}")
        kod, _, blad = await git(settings, root, "merge", "--no-ff", "-m", f"Scalenie sesji „{tytul}”", galaz)
        if kod == 0:
            return {"scalono": True, "konflikty": [], "galaz": galaz, "galaz_bazowa": baza}
        _, lista, _ = await git(settings, root, "diff", "--name-only", "--diff-filter=U", "-z")
        konflikty = [sciezka for sciezka in lista.split("\x00") if sciezka]
        await git(settings, root, "merge", "--abort")
        wynik: dict[str, Any] = {
            "scalono": False,
            "konflikty": konflikty,
            "galaz": galaz,
            "galaz_bazowa": baza,
        }
        if not konflikty:
            wynik["komunikat"] = (
                "Scalenie się nie powiodło – zmiany w katalogu projektu kolidują ze scalanymi plikami. "
                "Zatwierdź je albo cofnij i spróbuj ponownie."
            )
        return wynik


async def blokujaca_sesja(
    database: Database, owner: uuid.UUID, workspace: str, pomin: uuid.UUID | None = None
) -> Conversation | None:
    """Sesja z trwającym przebiegiem, która pisze do wspólnego drzewa projektu (albo ``None``).

    Sesje z osobnym drzewem nie blokują – piszą gdzie indziej.
    """
    async with database.session() as session:
        zapytanie = (
            select(Conversation)
            .join(Run, Run.conversation_id == Conversation.id)
            .where(Conversation.owner_id == owner, Run.status.in_(ACTIVE_STATUSES))
            .order_by(Conversation.updated_at.desc())
        )
        rozmowy = (await session.scalars(zapytanie)).unique().all()
    for rozmowa in rozmowy:
        meta = rozmowa.meta or {}
        if rozmowa.id == pomin or meta.get("workspace") != workspace or meta.get("mode") != "code":
            continue
        if not meta.get("drzewo"):
            return rozmowa
    return None


def komunikat_blokady(rozmowa: Conversation) -> str:
    return f"W projekcie pracuje sesja „{rozmowa.title}”. Zmiany będą możliwe po zakończeniu jej przebiegu."
