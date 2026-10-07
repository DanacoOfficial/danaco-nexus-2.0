"""Układ jednostek usług wspólnych serwera ns341156: konta, ścieżki, programy i limity.

Testy przeniesione z nexus-ai (`backend/tests/test_jednostki_systemd.py`) i rozbite na tematy.
"""

from __future__ import annotations

import re

from paths import KORZEN, jednostki_ns341156, uslugi_ns341156, wartosci_ns341156, wiersze


def test_bazy_maja_pierwszenstwo() -> None:
    for nazwa in ("postgres", "valkey", "qdrant"):
        assert "CPUWeight=200" in wiersze(f"danaco-nexus-{nazwa}.service"), nazwa
    assert "RequiresMountsFor=/danaco" in wiersze("danaco-nexus-languagetool.service")


def test_bez_ukladu_starego_serwera() -> None:
    """Gotowe jednostki starego serwera (danaco-server, konto danaco-serwis) nie wracają do repozytorium."""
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


def test_jednostki_nie_zaleza_od_drzewa_roboczego_ani_pustych_wpisow() -> None:
    for nazwa, tekst in jednostki_ns341156().items():
        # Przełączenie gałęzi w drzewie roboczym zmieniałoby produkcję.
        for obce in (
            "/danaco/projekty",
            "/danaco-projects/danaco-nexus-1.0/nexus/kod",
            "danaco-serwis",
            "danaco-projekty",
        ):
            assert not [w for w in tekst.splitlines() if obce in w], f"{nazwa}: {obce}"
        # Wpis bez wartości zeruje ustawienie, np. pusty ReadWritePaths= kasuje wcześniejsze.
        # Wyjątek zamierzony: pusty CapabilityBoundingSet= to pusty zbiór uprawnień.
        puste = re.findall(r"^([A-Za-z]+)=[ \t]*$", tekst, re.MULTILINE)
        assert not [klucz for klucz in puste if klucz != "CapabilityBoundingSet"], nazwa


def test_programy_uslug_leza_w_katalogach_z_pliku_wartosci() -> None:
    wartosci = wartosci_ns341156()
    dozwolone = tuple(f"{w}/" for k, w in wartosci.items() if k.startswith("PROGRAMY_"))
    for nazwa, tekst in jednostki_ns341156().items():
        for program in re.findall(r"/danaco/(?:programy|uslugi)/[^\s]+", tekst):
            assert f"{program}/".startswith(dozwolone), f"{nazwa}: {program}"
    assert not {
        p for t in uslugi_ns341156().values() for p in re.findall(r"/danaco/programy/[^\s]+", t)
    }


def test_uslugi_uruchamiaja_programy_z_katalogu_uslug() -> None:
    for nazwa, usluga in (
        ("danaco-nexus-postgres.service", "postgresql"),
        ("danaco-nexus-valkey.service", "valkey"),
        ("danaco-nexus-qdrant.service", "qdrant"),
        ("danaco-nexus-languagetool.service", "languagetool"),
    ):
        start = [w for w in wiersze(nazwa) if w.startswith("ExecStart=")]
        assert len(start) == 1 and f"/danaco/uslugi/{usluga}/" in start[0], f"{nazwa}: {start}"
    (start,) = [
        w for w in wiersze("danaco-nexus-languagetool.service") if w.startswith("ExecStart=")
    ]
    assert start.startswith("ExecStart=/danaco/uslugi/java/jdk-21/bin/java "), start


def test_kazda_usluga_ma_konto_jezyk_i_powiadomienie_o_awarii() -> None:
    wartosci = wartosci_ns341156()
    assert len(jednostki_ns341156()) == 6 and len(uslugi_ns341156()) == 4
    powiadom = wiersze("danaco-powiadom@.service")
    # Powiadomienie działa jako root (hasło poczty w pliku roota, stan każdej jednostki).
    assert not [w for w in powiadom if w.startswith(("User=", "OnFailure="))]
    assert "ExecStart=/usr/local/sbin/danaco-powiadom %i" in powiadom
    for nazwa in uslugi_ns341156():
        w = wiersze(nazwa)
        konto = wartosci["NEXUS_UZYTKOWNIK"]
        grupa = wartosci["NEXUS_GRUPA"]
        assert f"User={konto}" in w and f"Group={grupa}" in w, nazwa
        assert "Environment=LANG=C.UTF-8" in w, nazwa
        # Każda usługa zgłasza upadek e-mailem — także przy samoczynnym restarcie.
        assert "OnFailure=danaco-powiadom@%n.service" in w, nazwa
        assert [x for x in w if x.startswith("RequiresMountsFor=")] in (
            [],
            ["RequiresMountsFor=/danaco"],
        )
