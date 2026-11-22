# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rozpakowanie archiwów tar i zip bez wyjścia poza katalog docelowy."""

from __future__ import annotations

import os
import shutil
import stat
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

from .errors import BladInstalacji

LIMIT_ROZPAKOWANIA = 4 * 1024**3
_BLOK = 1 << 20


def _nazwa_wzgledna(nazwa: str, pomin_poziomy: int) -> PurePosixPath | None:
    """Nazwa wpisu po pominięciu katalogu nadrzędnego; None dla samego katalogu nadrzędnego."""
    sciezka = PurePosixPath(nazwa)
    if sciezka.is_absolute() or ".." in sciezka.parts:
        raise BladInstalacji(f"archiwum: niedozwolona ścieżka {nazwa}")
    czesci = [c for c in sciezka.parts if c != "."]
    if len(czesci) <= pomin_poziomy:
        return None
    return PurePosixPath(*czesci[pomin_poziomy:])


def _cel_dowiazania_w_katalogu(wpis: PurePosixPath, cel: str) -> bool:
    """Dowiązanie względne, którego cel zostaje wewnątrz archiwum."""
    if PurePosixPath(cel).is_absolute():
        return False
    glebokosc = len(wpis.parent.parts)
    for czesc in PurePosixPath(cel).parts:
        glebokosc += -1 if czesc == ".." else 0 if czesc == "." else 1
        if glebokosc < 0:
            return False
    return True


def _rozpakuj_tar(archiwum: Path, cel: Path, pomin_poziomy: int) -> None:
    lacznie = 0
    with tarfile.open(archiwum) as tar:
        for wpis in tar:
            wzgledna = _nazwa_wzgledna(wpis.name, pomin_poziomy)
            if wzgledna is None:
                continue
            if wpis.isdev() or wpis.isfifo():
                raise BladInstalacji(f"archiwum: plik specjalny {wpis.name}")
            if wpis.issym() and not _cel_dowiazania_w_katalogu(wzgledna, wpis.linkname):
                raise BladInstalacji(f"archiwum: dowiązanie {wpis.name} wychodzi poza katalog")
            if wpis.islnk():
                twarde = _nazwa_wzgledna(wpis.linkname, pomin_poziomy)
                if twarde is None:
                    raise BladInstalacji(f"archiwum: dowiązanie twarde {wpis.name} poza katalogiem")
                wpis.linkname = str(twarde)
            lacznie += wpis.size
            if lacznie > LIMIT_ROZPAKOWANIA:
                raise BladInstalacji("archiwum: rozpakowane dane przekraczają limit")
            tar.extract(wpis.replace(name=str(wzgledna), deep=False), cel, filter="data")


def _rozpakuj_zip(archiwum: Path, cel: Path, pomin_poziomy: int) -> None:
    lacznie = 0
    with zipfile.ZipFile(archiwum) as zbior:
        for wpis in zbior.infolist():
            wzgledna = _nazwa_wzgledna(wpis.filename, pomin_poziomy)
            if wzgledna is None:
                continue
            tryb = wpis.external_attr >> 16
            if stat.S_ISLNK(tryb):
                raise BladInstalacji(f"archiwum: dowiązanie {wpis.filename} w zip")
            miejsce = cel / wzgledna
            if wpis.is_dir():
                miejsce.mkdir(parents=True, exist_ok=True)
                continue
            lacznie += wpis.file_size
            if lacznie > LIMIT_ROZPAKOWANIA:
                raise BladInstalacji("archiwum: rozpakowane dane przekraczają limit")
            miejsce.parent.mkdir(parents=True, exist_ok=True)
            with zbior.open(wpis) as zrodlo, miejsce.open("wb") as docelowy:
                shutil.copyfileobj(zrodlo, docelowy, _BLOK)
            os.chmod(miejsce, 0o755 if tryb & stat.S_IXUSR else 0o644)


def rozpakuj(archiwum: Path, format_: str, cel: Path, pomin_poziomy: int) -> None:
    """Rozpakowuje do pustego katalogu `cel`; odrzuca ścieżki i dowiązania wychodzące poza niego."""
    cel.mkdir(parents=True, exist_ok=True)
    try:
        if format_ == "zip":
            _rozpakuj_zip(archiwum, cel, pomin_poziomy)
        else:
            _rozpakuj_tar(archiwum, cel, pomin_poziomy)
    except (tarfile.TarError, zipfile.BadZipFile, OSError) as blad:
        raise BladInstalacji(f"archiwum: {blad}") from blad
