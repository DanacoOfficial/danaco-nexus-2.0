# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Układ jednostek Nexusa 2.0: konta, ścieżki, programy, powiadomienie o awarii."""

from __future__ import annotations

import re

from paths import KORZEN, jednostki_2_0, wiersze

POWIADOMIENIE = "OnFailure=danaco-nexus-2-powiadom@%n.service"
JEDNOSTKI_PO_AWARII = (
    "danaco-nexus-2-postgres-production.service",
    "danaco-nexus-2-postgres-staging.service",
    "danaco-nexus-2-postgres-ci.service",
    "danaco-nexus-2-qdrant-staging.service",
    "danaco-nexus-2-valkey-staging.service",
)


def test_bez_ukladu_starego_serwera() -> None:
    """Gotowe jednostki starego serwera (dawny serwer drugi, konto danaco-serwis) nie wracają do repozytorium."""
    gotowe = [
        p.name
        for p in (KORZEN / "apps" / "services").iterdir()
        if p.suffix in {".service", ".timer", ".target"}
    ]
    assert not gotowe, gotowe
    ze_starym_kontem = [
        str(p.relative_to(KORZEN))
        for katalog in ("apps/services", "apps/server")
        for p in (KORZEN / katalog).rglob("*")
        if p.is_file() and "danaco-serwis" in p.read_text(encoding="utf-8", errors="ignore")
    ]
    assert not ze_starym_kontem, ze_starym_kontem


def test_jednostki_nie_zaleza_od_nexusa_1_0_ani_pustych_wpisow() -> None:
    for nazwa, tekst in jednostki_2_0().items():
        for obce in (
            "/danaco/projekty",
            "/danaco-nexus/danaco-projects/danaco-nexus-1.0",
            "danaco-serwis",
            "danaco-projekty",
            "danaco-nexus.target",
        ):
            assert not [w for w in tekst.splitlines() if obce in w], f"{nazwa}: {obce}"
        assert "User=danaco-nexus" not in tekst.splitlines(), nazwa
        # Wpis bez wartości zeruje ustawienie, np. pusty ReadWritePaths= kasuje wcześniejsze.
        puste = re.findall(r"^([A-Za-z]+)=[ \t]*$", tekst, re.MULTILINE)
        assert not [klucz for klucz in puste if klucz != "CapabilityBoundingSet"], nazwa


def test_nazwy_jednostek_maja_prefiks_2_0() -> None:
    zle = [n for n in jednostki_2_0() if not n.startswith("danaco-nexus-2-")]
    assert not zle, zle


def test_programy_usług_leza_w_katalogu_uslug() -> None:
    for nazwa, tekst in jednostki_2_0().items():
        assert not re.findall(r"/danaco-nexus/danaco-programs/[^\s]+", tekst), nazwa


def test_klastry_postgresql_uruchamiaja_program_z_katalogu_uslug() -> None:
    for nazwa in jednostki_2_0():
        if not nazwa.startswith("danaco-nexus-2-postgres-") or "cleanup" in nazwa:
            continue
        (start,) = [w for w in wiersze(nazwa) if w.startswith("ExecStart=")]
        assert start.startswith("ExecStart=/danaco-nexus/danaco-services/postgresql/"), f"{nazwa}: {start}"


def test_jednostki_usług_zgłaszają_upadek_powiadomieniem_2_0() -> None:
    for nazwa in JEDNOSTKI_PO_AWARII:
        assert POWIADOMIENIE in wiersze(nazwa), nazwa
    powiadomienie = wiersze("danaco-nexus-2-powiadom@.service")
    # Powiadomienie działa jako root (hasło poczty w pliku roota, stan każdej jednostki).
    assert not [w for w in powiadomienie if w.startswith(("User=", "OnFailure="))]
    assert "ExecStart=/usr/local/sbin/danaco-nexus-2-powiadom %i" in powiadomienie
