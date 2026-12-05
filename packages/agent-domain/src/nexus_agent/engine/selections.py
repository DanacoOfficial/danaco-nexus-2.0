# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/engine/selections.py
# Responsibility:   Implements selections.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Zaznaczenie obiektu myszką przez człowieka: prośba agenta i odpowiedź z okna rozmowy.

Obiekt do wycięcia wskazuje człowiek, a nie agent. Agent
pokazuje zdjęcie albo pierwszą klatkę filmu i prosi „kliknij, co wyciąć”; człowiek klika
obiekt, obszary do pominięcia albo rysuje ramkę, a współrzędne wracają do agenta, który
uruchamia ``sam3`` przez ``run_program``.

Prośba i odpowiedź to pliki JSON w ``<data_dir>/zaznaczenia`` — piszą je dwa procesy
(serwer narzędzi agenta i API okna), które dzielą katalog danych, a nie połączenie z bazą.
Odpowiedź przyjmuje wyłącznie konto, do którego należy prośba.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

#: Jak długo prośba czeka na człowieka, zanim agent dostanie „brak odpowiedzi”.
DEFAULT_TIME_S = 600
#: Najwięcej punktów jednego rodzaju — więcej nie poprawia maski, a zapycha polecenie.
MAX_POINTS = 40


class SelectionError(Exception):
    """Prośba nie istnieje, należy do innego konta albo odpowiedź jest niepoprawna."""


def directory(data_dir: Path) -> Path:
    path = data_dir / "zaznaczenia"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _save(target: Path, data: dict[str, Any]) -> None:
    handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".", suffix=".json")
    with os.fdopen(handle, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False)
    os.replace(temporary, target)


def _read(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def create(data_dir: Path, **fields: Any) -> dict[str, Any]:
    """Nowa prośba o zaznaczenie; zwraca ją razem z identyfikatorem."""
    request = {"id": uuid.uuid4().hex, "utworzono": time.time(), **fields}
    _save(directory(data_dir) / f"{request['id']}.prosba.json", request)
    return request


def request(data_dir: Path, identifier: str) -> dict[str, Any]:
    if not identifier.isalnum() or len(identifier) > 64:
        raise SelectionError("Nie ma takiej prośby o zaznaczenie.")
    data = _read(directory(data_dir) / f"{identifier}.prosba.json")
    if data is None:
        raise SelectionError("Nie ma takiej prośby o zaznaczenie.")
    return data


def _points(value: Any, width: int, height: int, name: str) -> list[list[int]]:
    if not isinstance(value, list) or len(value) > MAX_POINTS:
        raise SelectionError(f"{name}: najwyżej {MAX_POINTS} punktów.")
    result = []
    for point in value:
        if not (isinstance(point, list | tuple) and len(point) == 2):
            raise SelectionError(f"{name}: punkt to para [x, y].")
        x, y = (round(float(v)) for v in point)
        if not (0 <= x < width and 0 <= y < height):
            raise SelectionError(f"{name}: punkt ({x}, {y}) leży poza obrazem {width}×{height}.")
        result.append([x, y])
    return result


def response(
    data_dir: Path,
    identifier: str,
    owner: uuid.UUID,
    points: Any,
    skipped: Any,
    ramka: Any,
    cancel: bool = False,
) -> dict[str, Any]:
    """Zapisuje odpowiedź człowieka; współrzędne w pikselach oryginału, sprawdzone z wymiarami."""
    data = request(data_dir, identifier)
    if str(data.get("wlasciciel")) != str(owner):
        raise SelectionError("Nie ma takiej prośby o zaznaczenie.")
    if cancel:
        result: dict[str, Any] = {"anulowano": True}
    else:
        width, height = int(data["szerokosc"]), int(data["wysokosc"])
        result = {
            "anulowano": False,
            "punkty": _points(points or [], width, height, "Obiekt"),
            "pominiete": _points(skipped or [], width, height, "Pominięte"),
            "ramka": None,
        }
        if ramka:
            if not (isinstance(ramka, list | tuple) and len(ramka) == 4):
                raise SelectionError("Ramka to cztery liczby: x0, y0, x1, y1.")
            x0, y0, x1, y1 = (round(float(v)) for v in ramka)
            x0, x1 = sorted((max(0, min(x0, width - 1)), max(0, min(x1, width - 1))))
            y0, y1 = sorted((max(0, min(y0, height - 1)), max(0, min(y1, height - 1))))
            if x1 - x0 < 2 or y1 - y0 < 2:
                raise SelectionError("Ramka jest za mała.")
            result["ramka"] = [x0, y0, x1, y1]
        if not (result["punkty"] or result["ramka"]):
            raise SelectionError("Kliknij obiekt albo narysuj wokół niego ramkę.")
    _save(directory(data_dir) / f"{identifier}.odpowiedz.json", {**result, "czas": time.time()})
    return result


def wait(data_dir: Path, identifier: str, cancelled: Any, limit_s: float) -> dict[str, Any] | None:
    """Czeka na odpowiedź; ``None`` po czasie. ``anulowane()`` przerywa czekanie (zatrzymanie
    zadania)."""
    path = directory(data_dir) / f"{identifier}.odpowiedz.json"
    deadline = time.monotonic() + limit_s
    while time.monotonic() < deadline:
        data = _read(path)
        if data is not None:
            return data
        if cancelled():
            return None
        time.sleep(0.5)
    return None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
