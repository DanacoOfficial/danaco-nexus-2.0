# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Archiwa i pliki blokady składane w testach instalatora programów."""

from __future__ import annotations

import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path
from typing import Any


def suma(sciezka: Path) -> str:
    return hashlib.sha256(sciezka.read_bytes()).hexdigest()


def zrob_tar(sciezka: Path, pliki: dict[str, bytes], wykonywalne: tuple[str, ...] = ()) -> Path:
    with tarfile.open(sciezka, "w:gz") as tar:
        for nazwa, tresc in pliki.items():
            wpis = tarfile.TarInfo(nazwa)
            wpis.size = len(tresc)
            wpis.mode = 0o755 if nazwa in wykonywalne else 0o644
            tar.addfile(wpis, io.BytesIO(tresc))
    return sciezka


def dodaj_do_tar(sciezka: Path, wpis: tarfile.TarInfo, tresc: bytes = b"") -> Path:
    """Archiwum z jednym wpisem (np. dowiązaniem albo ścieżką z `..`)."""
    with tarfile.open(sciezka, "w:gz") as tar:
        tar.addfile(wpis, io.BytesIO(tresc))
    return sciezka


def zrob_zip(sciezka: Path, pliki: dict[str, bytes], wykonywalne: tuple[str, ...] = ()) -> Path:
    with zipfile.ZipFile(sciezka, "w") as zbior:
        for nazwa, tresc in pliki.items():
            info = zipfile.ZipInfo(nazwa)
            info.external_attr = (0o100755 if nazwa in wykonywalne else 0o100644) << 16
            zbior.writestr(info, tresc)
    return sciezka


def wpis_blokady(nazwa_programu: str, archiwum: Path, **zmiany: Any) -> dict[str, Any]:
    format_ = "zip" if archiwum.suffix == ".zip" else "tar.gz"
    wpis: dict[str, Any] = {
        "nazwa": nazwa_programu,
        "wersja": "1.0.0",
        "adres": f"https://example.invalid/{archiwum.name}",
        "sha256": suma(archiwum),
        "rozmiar": archiwum.stat().st_size,
        "format": format_,
        "pomin_poziomy": 1,
        "katalog": f"/danaco-nexus/danaco-services/{nazwa_programu}/1.0.0",
        "zrodlo_sumy": "test",
    }
    wpis.update(zmiany)
    return {klucz: wartosc for klucz, wartosc in wpis.items() if wartosc is not None}


def zapisz_blokade(sciezka: Path, wpisy: list[dict[str, Any]]) -> Path:
    sciezka.write_text(json.dumps({"schemat": 1, "programy": wpisy}), encoding="utf-8")
    return sciezka
