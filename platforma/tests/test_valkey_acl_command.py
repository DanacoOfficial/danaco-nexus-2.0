# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Polecenie `python -m server.valkey_acl` i konfiguracja instancji Valkey z plików wartości."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from paths import KORZEN, SZABLONY
from server import secrets_write, valkey_acl
from server.secrets_manifest import KATALOG_SRODOWISKA
from server.secrets_write import BladSekretu
from services import configs
from services.files import czytaj
from services.registry import wczytaj_rejestr
from services.valkey_acl import KATALOG_INSTANCJI
from services.values import wczytaj_wartosci

REJESTR = wczytaj_rejestr()
SZABLON = SZABLONY / "valkey-ecosystem" / "valkey.conf.template"


@pytest.fixture
def korzen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    for skladnik in REJESTR:
        for srodowisko in ("produkcja", "test", "przedsionek"):
            (tmp_path / KATALOG_SRODOWISKA[srodowisko] / skladnik["id_kodu"]).mkdir(parents=True)
    for katalog in KATALOG_INSTANCJI.values():
        (tmp_path / katalog / "shared").mkdir(parents=True, exist_ok=True)
    return tmp_path


def _polecenie(korzen: Path, *argumenty: str) -> int:
    return valkey_acl.main(["--korzen", str(korzen), *argumenty])


def test_hasla_bez_wykonaj_tylko_planuja(korzen: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _polecenie(korzen, "hasla", "produkcja") == 0
    assert capsys.readouterr().out.count("BRAK ") == 24
    assert not (korzen / "production" / "home" / "secrets").exists()


def test_hasla_zaklada_pliki_0600_i_nie_nadpisuje_istniejacych(korzen: Path) -> None:
    assert _polecenie(korzen, "hasla", "produkcja", "--wykonaj") == 0
    plik = korzen / "production" / "home" / "secrets" / "valkey-haslo"
    assert stat.S_IMODE(plik.stat().st_mode) == 0o600
    assert len(plik.read_text(encoding="utf-8").strip()) == 48
    pierwsze = plik.read_text(encoding="utf-8")
    assert _polecenie(korzen, "hasla", "produkcja", "--wykonaj") == 0
    assert plik.read_text(encoding="utf-8") == pierwsze


def test_render_bez_hasel_wymienia_brakujace_pliki(
    korzen: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _polecenie(korzen, "render", "produkcja", "-o", str(korzen / "u.acl")) == 2
    assert "brak plików z hasłami" in capsys.readouterr().err


def test_render_sprawdz_kontrola_i_prawa_pliku(korzen: Path) -> None:
    _polecenie(korzen, "hasla", "przedsionki", "--wykonaj")
    plik = korzen / "staging" / "nexus-home" / "data" / "valkey" / "users.acl"
    assert _polecenie(korzen, "render", "przedsionki", "--sprawdz") == 1
    assert _polecenie(korzen, "render", "przedsionki") == 0
    assert stat.S_IMODE(plik.stat().st_mode) == 0o640
    assert _polecenie(korzen, "render", "przedsionki", "--sprawdz") == 0
    assert _polecenie(korzen, "kontrola", "przedsionki") == 0
    plik.write_text(plik.read_text(encoding="utf-8").replace("user default off", ""))
    assert _polecenie(korzen, "kontrola", "przedsionki") == 1
    assert _polecenie(korzen, "render", "przedsionki", "--sprawdz") == 1


def test_plik_acl_nie_zawiera_hasel(korzen: Path) -> None:
    _polecenie(korzen, "hasla", "produkcja", "--wykonaj")
    haslo = (korzen / "production" / "billing" / "secrets" / "valkey-haslo").read_text().strip()
    assert haslo not in valkey_acl.renderuj(REJESTR, korzen, "produkcja")


def test_zaladuj_bez_gniazda_konczy_sie_bledem_uzycia(korzen: Path, tmp_path: Path) -> None:
    _polecenie(korzen, "hasla", "produkcja", "--wykonaj")
    assert _polecenie(korzen, "zaladuj", "produkcja", "--gniazdo", str(tmp_path / "brak.sock")) == 2


def test_sciezka_hasla_wymaga_sekretu_w_rejestrze() -> None:
    bez_sekretu = [{"id_kodu": "x", "sekrety": [], "srodowiska": {}}]
    with pytest.raises(BladSekretu, match="rejestr bez sekretu"):
        valkey_acl._sciezka_hasla(
            bez_sekretu, Path("/"), valkey_acl.UzytkownikValkey("u", "produkcja", "x")
        )


@pytest.mark.parametrize("instancja", ["produkcja", "przedsionki"])
def test_konfiguracja_instancji_ma_acl_gniazdo_770_i_zadnego_tcp(instancja: str) -> None:
    wartosci = wczytaj_wartosci(
        KORZEN / "apps" / "server" / f"values-valkey-{KATALOG_INSTANCJI[instancja]}.env"
    )
    tekst = configs.renderuj(czytaj(SZABLON), wartosci)
    wpisy = {w.split()[0]: w.split()[1:] for w in tekst.splitlines() if w and w[0] != "#"}
    assert wpisy["port"] == ["0"]
    assert wpisy["unixsocketperm"] == ["770"]
    assert wpisy["unixsocket"] == [
        f"/run/danaco-nexus-sockets/{KATALOG_INSTANCJI[instancja]}/valkey.sock"
    ]
    assert wpisy["aclfile"] == [
        valkey_acl.sciezka_acl(Path(valkey_acl.KORZEN_SRODOWISK), instancja).as_posix()
    ]
    assert "requirepass" not in wpisy
    assert "{{" not in tekst
