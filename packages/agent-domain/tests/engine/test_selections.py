# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/tests/engine/test_selections.py
# Responsibility:   Implements test_selections.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Prośba o zaznaczenie obiektu: zapis, odpowiedź człowieka, kontrola współrzędnych i czekanie."""

from __future__ import annotations

import threading
import uuid
from pathlib import Path

import pytest

from nexus_agent.engine import selections
from nexus_agent.engine.selections import SelectionError

OWNER = uuid.uuid4()


def _request(tmp_path: Path) -> str:
    created = selections.create(
        tmp_path, wlasciciel=str(OWNER), szerokosc=100, wysokosc=50
    )
    assert selections.request(tmp_path, created["id"])["szerokosc"] == 100
    return created["id"]


def test_request_rejects_unknown_and_unsafe_identifiers(tmp_path: Path) -> None:
    for identifier in ("../x", "a" * 65, uuid.uuid4().hex):
        with pytest.raises(SelectionError):
            selections.request(tmp_path, identifier)
    broken = selections.directory(tmp_path) / "abc.prosba.json"
    broken.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(SelectionError):
        selections.request(tmp_path, "abc")


def test_response_with_points_and_frame(tmp_path: Path) -> None:
    identifier = _request(tmp_path)
    result = selections.response(
        tmp_path, identifier, OWNER, [[10.4, 20.6]], [(1, 1)], [90, 40, 5.2, 3]
    )
    assert result == {
        "anulowano": False,
        "punkty": [[10, 21]],
        "pominiete": [[1, 1]],
        "ramka": [5, 3, 90, 40],
    }
    assert selections.wait(tmp_path, identifier, lambda: False, 1)["punkty"] == [
        [10, 21]
    ]


def test_frame_is_clamped_to_image(tmp_path: Path) -> None:
    identifier = _request(tmp_path)
    result = selections.response(
        tmp_path, identifier, OWNER, None, None, [-20, -5, 500, 500]
    )
    assert result["ramka"] == [0, 0, 99, 49] and result["punkty"] == []


@pytest.mark.parametrize(
    ("points", "skipped", "frame", "message"),
    [
        ([[100, 0]], None, None, "poza obrazem"),
        ([[1, 2, 3]], None, None, "para"),
        ("1,2", None, None, "najwyżej"),
        ([[1, 1]] * 41, None, None, "najwyżej"),
        ([[1, 1]], [[0, 50]], None, "Pominięte"),
        (None, None, [1, 2, 3], "cztery"),
        (None, None, [10, 10, 11, 30], "za mała"),
        (None, None, None, "Kliknij"),
    ],
)
def test_invalid_responses(
    tmp_path: Path, points: object, skipped: object, frame: object, message: str
) -> None:
    identifier = _request(tmp_path)
    with pytest.raises(SelectionError, match=message):
        selections.response(tmp_path, identifier, OWNER, points, skipped, frame)
    assert not (
        selections.directory(tmp_path) / f"{identifier}.odpowiedz.json"
    ).exists()


def test_other_owner_cannot_answer_and_cancel_is_saved(tmp_path: Path) -> None:
    identifier = _request(tmp_path)
    with pytest.raises(SelectionError, match="Nie ma takiej"):
        selections.response(tmp_path, identifier, uuid.uuid4(), [[1, 1]], None, None)
    assert selections.response(
        tmp_path, identifier, OWNER, None, None, None, cancel=True
    ) == {"anulowano": True}
    assert selections.wait(tmp_path, identifier, lambda: False, 1)["anulowano"] is True


def test_wait_stops_on_cancel_timeout_and_late_answer(tmp_path: Path) -> None:
    identifier = _request(tmp_path)
    assert selections.wait(tmp_path, identifier, lambda: True, 5) is None
    assert selections.wait(tmp_path, identifier, lambda: False, 0) is None
    timer = threading.Timer(
        0.2, selections.response, (tmp_path, identifier, OWNER, [[3, 4]], None, None)
    )
    timer.start()
    try:
        assert selections.wait(tmp_path, identifier, lambda: False, 5)["punkty"] == [
            [3, 4]
        ]
    finally:
        timer.join()


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
