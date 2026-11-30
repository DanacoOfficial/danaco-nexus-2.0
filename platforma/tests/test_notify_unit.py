# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Jednostka powiadomienia o awarii Nexusa 2.0 i jej użycie w `OnFailure` jednostek 2.0."""

from __future__ import annotations

from paths import KORZEN, SZABLONY
from services import units
from services.values import wczytaj_wartosci

NOTIFY_DIR = SZABLONY / "powiadom"
UNIT_VALUES = wczytaj_wartosci(KORZEN / "apps" / "server" / "values-units-staging.env")
NOTIFY = "danaco-nexus-2-powiadom@.service"


def test_szablon_renderuje_jednostke_z_programem_2_0() -> None:
    rendered = units.renderuj_katalog(NOTIFY_DIR, UNIT_VALUES, None)
    assert list(rendered) == [NOTIFY]
    lines = rendered[NOTIFY].splitlines()
    assert "ExecStart=/usr/local/sbin/danaco-nexus-2-powiadom %i" in lines
    assert "Type=oneshot" in lines
    assert not [w for w in lines if w.startswith(("User=", "OnFailure="))]


def test_szablony_2_0_nie_wskazuja_powiadomienia_1_0() -> None:
    subdirs = [p for p in SZABLONY.iterdir() if p.is_dir()]
    texts = [f.read_text(encoding="utf-8") for d in subdirs for f in d.rglob("*.template")]
    assert texts
    assert not [t for t in texts if "OnFailure=danaco-powiadom@" in t]
