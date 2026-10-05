"""Wspólne przygotowanie rejestru próbnego w katalogu tymczasowym."""

from __future__ import annotations

from pathlib import Path

import pytest

from nexus_releases.storage import Magazyn, magazyn_skladnika

#: Wersje w kolejności budowy (nazwy sortują się jak daty).
WERSJE = [f"2026010{numer}-120000-abc{numer:04d}" for numer in range(1, 9)]


def zaloz_wersje(magazyn: Magazyn, wersje: list[str]) -> None:
    for wersja in wersje:
        (magazyn.wersje / wersja / "files").mkdir(parents=True)


@pytest.fixture
def magazyn(tmp_path: Path) -> Magazyn:
    """Magazyn składnika `identity` z ośmioma wersjami i bez kanałów."""
    magazyn = magazyn_skladnika(tmp_path / "releases", "identity", tmp_path / "locks")
    zaloz_wersje(magazyn, WERSJE)
    return magazyn
