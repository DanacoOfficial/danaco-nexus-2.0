# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Plik blokady programów: sumy, adresy HTTPS, układ katalogów i odmowa przed rozpakowaniem."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from archives import wpis_blokady, zapisz_blokade, zrob_tar
from paths import KORZEN
from server import install
from server.errors import KOD_SUMA, BladBlokady
from server.programs import FORMATY, KATALOGI_WLASNE, PLIK_BLOKADY, wczytaj_blokade

WYMAGANE_PROGRAMY = {
    "valkey", "nextcloud", "qdrant", "frankenphp", "stalwart", "caddy", "languagetool", "jdk",
    "prometheus", "alertmanager", "loki", "alloy", "tempo", "grafana", "blackbox-exporter",
    "node",
}  # fmt: skip


def test_plik_blokady_jest_w_serwer() -> None:
    assert PLIK_BLOKADY == KORZEN / "apps" / "server" / "programs.lock.json"


def test_kazdy_wpis_ma_sume_64_znaki_i_adres_https() -> None:
    surowe = json.loads(PLIK_BLOKADY.read_text(encoding="utf-8"))["programy"]
    assert surowe
    for wpis in surowe:
        assert len(wpis["sha256"]) == 64, wpis["nazwa"]
        assert set(wpis["sha256"]) <= set("0123456789abcdef"), wpis["nazwa"]
        assert wpis["adres"].startswith("https://"), wpis["nazwa"]


def test_blokada_obejmuje_programy_z_planu() -> None:
    assert set(wczytaj_blokade()) == WYMAGANE_PROGRAMY


def test_programy_maja_katalog_nazwa_wersja_i_znany_format() -> None:
    for nazwa, program in wczytaj_blokade().items():
        korzen = KATALOGI_WLASNE.get(nazwa, Path("/danaco-nexus/danaco-services") / nazwa)
        assert program.katalog == korzen / program.wersja
        assert program.format in FORMATY
        assert program.rozmiar > 0


def test_sumy_sa_unikalne() -> None:
    sumy = [p.sha256 for p in wczytaj_blokade().values()]
    assert len(set(sumy)) == len(sumy)


@pytest.mark.parametrize(
    ("zmiana", "komunikat"),
    [
        ({"sha256": "abc"}, "64 znaki"),
        ({"sha256": "A" * 64}, "64 znaki"),
        ({"adres": "http://example.invalid/a.tar.gz"}, "HTTPS"),
        ({"format": "rar"}, "format"),
        ({"rozmiar": 0}, "rozmiar"),
        ({"pomin_poziomy": 2}, "pomin_poziomy"),
        ({"katalog": "/danaco-nexus/danaco-services/inny/1.0.0"}, "katalog"),
        ({"nazwa": "Zla Nazwa"}, "nazwa"),
        ({"nieznane": 1}, "nieznane pola"),
        ({"nazwa_pliku": "plik"}, "nazwa_pliku"),
        ({"wersja": None}, "brak pola wersja"),
    ],
)
def test_niepoprawny_wpis_jest_odrzucany(tmp_path: Path, zmiana: dict, komunikat: str) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", {"x/plik": b"1"})
    blokada = zapisz_blokade(tmp_path / "b.json", [wpis_blokady("x", archiwum, **zmiana)])
    with pytest.raises(BladBlokady, match=komunikat):
        wczytaj_blokade(blokada)


@pytest.mark.parametrize(
    ("tresc", "komunikat"),
    [
        ("{zly", "nie można wczytać"),
        ("[]", "schematem"),
        ('{"schemat": 1, "programy": []}', "brak listy"),
        ('{"schemat": 2, "programy": [1]}', "schematem"),
        ('{"schemat": 1, "programy": [1]}', "nie jest obiektem"),
    ],
)
def test_niepoprawny_plik_blokady(tmp_path: Path, tresc: str, komunikat: str) -> None:
    plik = tmp_path / "b.json"
    plik.write_text(tresc, encoding="utf-8")
    with pytest.raises(BladBlokady, match=komunikat):
        wczytaj_blokade(plik)


def test_ten_sam_program_dwa_razy_jest_odrzucany(tmp_path: Path) -> None:
    archiwum = zrob_tar(tmp_path / "a.tar.gz", {"x/plik": b"1"})
    wpis = wpis_blokady("x", archiwum)
    with pytest.raises(BladBlokady, match="drugi raz"):
        wczytaj_blokade(zapisz_blokade(tmp_path / "b.json", [wpis, wpis]))


def test_podmienione_archiwum_konczy_sie_kodem_sumy_przed_rozpakowaniem(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    oryginal = zrob_tar(tmp_path / "oryginal.tar.gz", {"x/plik": b"prawdziwy"})
    podmienione = zrob_tar(tmp_path / "podmienione.tar.gz", {"x/plik": b"podmieniony"})
    blokada = zapisz_blokade(
        tmp_path / "b.json", [wpis_blokady("x", oryginal, rozmiar=podmienione.stat().st_size)]
    )
    korzen = tmp_path / "uslugi"

    def zabroniony_rozpakuj(*_argumenty: object) -> None:
        raise AssertionError("rozpakowanie przed sprawdzeniem sumy")

    monkeypatch.setattr(install, "rozpakuj", zabroniony_rozpakuj)
    kod = install.main(
        [
            "programy",
            "x",
            "--blokada",
            str(blokada),
            "--korzen",
            str(korzen),
            "--archiwum",
            f"x={podmienione}",
        ]
    )
    assert kod == KOD_SUMA != 0
    assert "niezgodna" in capsys.readouterr().err
    assert not (korzen / "x" / "1.0.0").exists()
    assert [p.name for p in (korzen / "x").iterdir()] == []
