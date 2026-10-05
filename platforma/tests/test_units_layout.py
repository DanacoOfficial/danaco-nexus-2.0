"""Układ jednostek serwera ns341156: konta, ścieżki, zależności, utwardzenie i limity.

Testy przeniesione z nexus-ai (`backend/tests/test_jednostki_systemd.py`) i rozbite na tematy.
"""

from __future__ import annotations

import pwd
import re
import subprocess
from pathlib import Path

import pytest

from paths import (
    KORZEN,
    jednostki_ns341156,
    uslugi_ns341156,
    wartosci_ns341156,
    wiersze,
    zaleznosci,
)

APLIKACJA = (
    "danaco-nexus-api.service",
    "danaco-nexus-worker.service",
    "danaco-nexus-przedsionek.service",
    "danaco-nexus-worker-przedsionek.service",
)
KONTA_PRZEDSIONKA = {
    "danaco-nexus-przedsionek.service",
    "danaco-nexus-worker-przedsionek.service",
    "danaco-nexus-valkey-przedsionek.service",
    "danaco-nexus-chmura-przedsionek.service",
    "danaco-nexus-chmura-cron-przedsionek.service",
}
#: Przełączniki, które psują piaskownicę bwrap (agent, terminal modułu Kod): zakrywają części /proc albo
#: blokują przestrzenie nazw — bwrap nie zamontuje własnego /proc.
PSUJA_BWRAP = (
    "ProtectKernelTunables=",
    "ProtectKernelLogs=",
    "ProtectHostname=",
    "RestrictNamespaces=",
)


def _wartosc_jednostki(wiersze_jednostki: list[str], klucz: str) -> list[str]:
    return [w.partition("=")[2] for w in wiersze_jednostki if w.startswith(f"{klucz}=")]


def test_aplikacja_startuje_po_valkey() -> None:
    """API, worker i przedsionek potrzebują Valkey (kolejka, zdarzenia): przy zimnym starcie nie mogą
    wstać przed nim ani bez niego. Przed oddzieleniem przedsionka korzysta on z Valkey produkcji."""
    for nazwa in APLIKACJA:
        zal = zaleznosci(jednostki_ns341156()[nazwa])
        assert "danaco-nexus-valkey.service" in zal["Wants"] & zal["After"], nazwa
        # Wants, nie Requires: restart Valkey nie może zabierać ze sobą API ani zadań w toku.
        assert "danaco-nexus-valkey.service" not in zal["Requires"], nazwa


def test_utwardzenie_i_limity_aplikacji() -> None:
    for nazwa in APLIKACJA:
        w = wiersze(nazwa)
        for wpis in (
            "CapabilityBoundingSet=",
            "PrivateDevices=true",
            "ProtectProc=invisible",
            "SystemCallArchitectures=native",
            "RestrictSUIDSGID=true",
            "LockPersonality=true",
        ):
            assert wpis in w, f"{nazwa}: {wpis}"
        assert not [x for x in w if x.startswith(PSUJA_BWRAP)], nazwa
        assert [x for x in w if x.startswith("MemoryMax=")], nazwa
        # Program ponad limit (także polecenie terminala modułu Kod w API) ginie sam, usługa zostaje.
        assert "OOMPolicy=continue" in w, nazwa
        # To samo konto co PostgreSQL: RemoveIPC= skasowałby jego pamięć dzieloną przy zatrzymaniu usług.
        assert not [x for x in w if x.startswith("RemoveIPC=")], nazwa


def test_workery_i_bazy_maja_limity_i_pierwszenstwo() -> None:
    for nazwa in ("danaco-nexus-worker.service", "danaco-nexus-worker-przedsionek.service"):
        assert {"OOMPolicy=continue", "MemorySwapMax=0"} <= set(wiersze(nazwa)), nazwa
    for nazwa in ("postgres", "valkey", "qdrant"):
        assert "CPUWeight=200" in wiersze(f"danaco-nexus-{nazwa}.service"), nazwa
    assert "RequiresMountsFor=/danaco" in wiersze("danaco-nexus-languagetool.service")


def test_terminal_ma_katalog_sesji_konta_z_uid_uzytkownika_jednostki() -> None:
    """Terminal modułu Kod zakłada zakres ``systemd-run --user``: jednostka API i przedsionka niesie
    ``XDG_RUNTIME_DIR`` konta z ``User=`` i zostawia ten jeden katalog widoczny mimo ``ProtectHome``.

    W jednostce systemowej ``%U`` to UID menedżera (0), więc UID pochodzi z pliku wartości;
    ``ProtectHome=true`` zakrywa ``/run/user``, stąd ``tmpfs`` z ``BindReadOnlyPaths=``.
    """
    wartosci = wartosci_ns341156()
    for nazwa, uzytkownik, uid in (
        ("danaco-nexus-api.service", "NEXUS_UZYTKOWNIK", "NEXUS_UID"),
        ("danaco-nexus-przedsionek.service", "PRZEDSIONEK_UZYTKOWNIK", "PRZEDSIONEK_UID"),
    ):
        w = wiersze(nazwa)
        katalog = f"/run/user/{wartosci[uid]}"
        assert f"XDG_RUNTIME_DIR={katalog}" in _wartosc_jednostki(w, "Environment"), nazwa
        assert _wartosc_jednostki(w, "ProtectHome") == ["tmpfs"], nazwa
        assert _wartosc_jednostki(w, "BindReadOnlyPaths") == [f"-{katalog}"], nazwa
        # ReadWritePaths= nie odwraca zakrycia /run/user, a brak katalogu w tmpfs zatrzymałby start (226).
        assert not [p for p in _wartosc_jednostki(w, "ReadWritePaths") if p.startswith("/run/")], (
            nazwa
        )
        assert _wartosc_jednostki(w, "User") == [wartosci[uzytkownik]], nazwa


def test_uid_z_pliku_wartosci_zgadza_sie_z_kontem_na_hoscie() -> None:
    wartosci = wartosci_ns341156()
    for uzytkownik, uid in (
        ("NEXUS_UZYTKOWNIK", "NEXUS_UID"),
        ("PRZEDSIONEK_UZYTKOWNIK", "PRZEDSIONEK_UID"),
    ):
        try:
            zapisany = pwd.getpwnam(wartosci[uzytkownik]).pw_uid
        except KeyError:
            continue  # konto usług istnieje tylko na serwerze
        assert str(zapisany) == wartosci[uid], (
            f"{uid} w pliku wartości różni się od UID konta na hoście"
        )


@pytest.mark.skipif(not Path("/usr/bin/systemd-analyze").exists(), reason="brak systemd-analyze")
def test_ocena_bezpieczenstwa_aplikacji(tmp_path: Path) -> None:
    """systemd-analyze security: API ≤ 5,0, proces roboczy ≤ 6,5."""
    for nazwa, prog in zip(APLIKACJA, (5.0, 6.5, 5.0, 6.5), strict=True):
        plik = tmp_path / nazwa
        plik.write_text(jednostki_ns341156()[nazwa], encoding="utf-8")
        ocena = subprocess.run(
            ["/usr/bin/systemd-analyze", "security", "--offline=true", str(plik)],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        ).stdout
        poziom = re.search(r"Overall exposure level for \S+: ([0-9.]+)", ocena)
        assert poziom and float(poziom[1]) <= prog, (
            f"{nazwa}: {poziom[1] if poziom else ocena[-300:]}"
        )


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
            "/danaco/nexus/repozytorium",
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
        ("danaco-nexus-chmura.service", "frankenphp"),
        ("danaco-nexus-chmura-cron.service", "frankenphp"),
        ("danaco-nexus-chmura-przedsionek.service", "frankenphp"),
        ("danaco-nexus-chmura-cron-przedsionek.service", "frankenphp"),
    ):
        start = [w for w in wiersze(nazwa) if w.startswith("ExecStart=")]
        assert len(start) == 1 and f"/danaco/uslugi/{usluga}/" in start[0], f"{nazwa}: {start}"
    (start,) = [
        w for w in wiersze("danaco-nexus-languagetool.service") if w.startswith("ExecStart=")
    ]
    assert start.startswith("ExecStart=/danaco/uslugi/java/jdk-21/bin/java "), start


def test_kazda_usluga_ma_konto_jezyk_i_powiadomienie_o_awarii() -> None:
    wartosci = wartosci_ns341156()
    assert len(jednostki_ns341156()) == 21 and len(uslugi_ns341156()) == 15
    powiadom = wiersze("danaco-powiadom@.service")
    # Powiadomienie działa jako root (hasło poczty w pliku roota, stan każdej jednostki).
    assert not [w for w in powiadom if w.startswith(("User=", "OnFailure="))]
    assert "ExecStart=/usr/local/sbin/danaco-powiadom %i" in powiadom
    for nazwa in uslugi_ns341156():
        w = wiersze(nazwa)
        przedsionek = nazwa in KONTA_PRZEDSIONKA
        konto = wartosci["PRZEDSIONEK_UZYTKOWNIK" if przedsionek else "NEXUS_UZYTKOWNIK"]
        grupa = wartosci["PRZEDSIONEK_GRUPA" if przedsionek else "NEXUS_GRUPA"]
        assert f"User={konto}" in w and f"Group={grupa}" in w, nazwa
        assert "Environment=LANG=C.UTF-8" in w, nazwa
        # Każda usługa zgłasza upadek e-mailem — także przy samoczynnym restarcie.
        assert "OnFailure=danaco-powiadom@%n.service" in w, nazwa
        assert [x for x in w if x.startswith("RequiresMountsFor=")] in (
            [],
            ["RequiresMountsFor=/danaco"],
        )
