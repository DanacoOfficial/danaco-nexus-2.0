"""Render plików usług dla serwera ns341156: wzorce z nexus-ai i układ nowego serwera."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from sciezki import SZABLONY_KONFIGURACJI, WZORCE, wartosci_ns341156
from uslugi import konfiguracje
from uslugi.pliki import czytaj

WZORCE_KONFIGURACJI = WZORCE / "konfiguracje"
DANE_NS341156 = "/danaco/nexus/aplikacja/produkcja/dane/"
SZABLONY = sorted(
    p.relative_to(SZABLONY_KONFIGURACJI) for p in SZABLONY_KONFIGURACJI.rglob("*.szablon")
)


def _wynik(szablon: Path) -> str:
    return konfiguracje.renderuj(czytaj(SZABLONY_KONFIGURACJI / szablon), wartosci_ns341156())


def _wpisy(szablon: str) -> list[list[str]]:
    return [
        wiersz.split()
        for wiersz in _wynik(Path(szablon)).splitlines()
        if wiersz.strip() and not wiersz.startswith("#")
    ]


def test_sa_wszystkie_szablony_uslug() -> None:
    assert [str(p) for p in SZABLONY] == [
        "chmura/Caddyfile.szablon",
        "chmura/php/nextcloud.ini.szablon",
        "postgres/pg_hba.conf.szablon",
        "postgres/pg_ident.conf.szablon",
        "qdrant/config.yaml.szablon",
        "valkey/valkey.conf.szablon",
    ]


@pytest.mark.parametrize("szablon", SZABLONY, ids=str)
def test_render_ns341156_jest_identyczny_ze_wzorcem(szablon: Path) -> None:
    wzorzec = WZORCE_KONFIGURACJI / szablon.with_suffix("")
    assert _wynik(szablon) == czytaj(wzorzec)


@pytest.mark.parametrize("szablon", SZABLONY, ids=str)
def test_repozytorium_trzyma_tylko_szablony(szablon: Path) -> None:
    gotowy = SZABLONY_KONFIGURACJI / szablon.with_suffix("")
    assert not gotowy.exists(), gotowy


@pytest.mark.parametrize("szablon", SZABLONY, ids=str)
def test_wartosci_ns341156_daja_uklad_nowego_serwera(szablon: Path) -> None:
    tekst = _wynik(szablon)
    assert "{{" not in tekst
    assert "danaco-serwis" not in tekst
    assert "/danaco/projekty" not in tekst
    sciezki = re.findall(r"/danaco/[^\s\"']+", tekst)
    assert [s for s in sciezki if not s.startswith(DANE_NS341156)] == []


def test_pg_hba_wpuszcza_przez_peer_role_aplikacji_bez_superuzytkownika() -> None:
    assert _wpisy("postgres/pg_hba.conf.szablon") == [
        ["local", "nextcloud", "nextcloud", "scram-sha-256"],
        ["local", "nextcloud_test", "nextcloud_test", "scram-sha-256"],
        ["local", "nexus_one_sync", "nexus_one_sync", "scram-sha-256"],
        ["local", "nexus_one_sync_test", "nexus_one_sync_test", "scram-sha-256"],
        ["local", "nexus", "nexus_app", "peer", "map=nexus"],
        ["local", "nexus_przedsionek", "nexus_test_app", "peer", "map=przedsionek"],
        ["local", "all", "danaco-nexus", "peer"],
        ["local", "replication", "danaco-nexus", "peer"],
    ]


def test_pg_ident_mapuje_konto_uslug_na_role_aplikacji() -> None:
    assert _wpisy("postgres/pg_ident.conf.szablon") == [
        ["nexus", "danaco-nexus", "nexus_app"],
        ["przedsionek", "danaco-nexus-test", "nexus_test_app"],
    ]


def test_qdrant_z_tokenami_jwt_dopiero_po_oddzieleniu_przedsionka() -> None:
    """jwt_rbac wymaga klucza API; do oddzielenia przedsionka wyłączony."""
    assert "  jwt_rbac: false\n" in _wynik(Path("qdrant/config.yaml.szablon"))
