"""Polecenie `python -m serwer.valkey_acl` i konfiguracja instancji Valkey z plików wartości."""

from __future__ import annotations

import stat
from pathlib import Path

import pytest

from sciezki import KORZEN, SZABLONY
from serwer import sekrety_zapis, valkey_acl
from serwer.sekrety_zapis import BladSekretu
from uslugi import konfiguracje
from uslugi.pliki import czytaj
from uslugi.rejestr import wczytaj_rejestr
from uslugi.wartosci import wczytaj_wartosci

REJESTR = wczytaj_rejestr()
SZABLON = SZABLONY / "valkey-ekosystem" / "valkey.conf.szablon"


@pytest.fixture
def korzen(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(sekrety_zapis, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    for skladnik in REJESTR:
        for srodowisko in ("produkcja", "test", "przedsionek"):
            (tmp_path / srodowisko / skladnik["id_kodu"]).mkdir(parents=True)
    (tmp_path / "wspolne").mkdir()
    return tmp_path


def _polecenie(korzen: Path, *argumenty: str) -> int:
    return valkey_acl.main(["--korzen", str(korzen), *argumenty])


def test_hasla_bez_wykonaj_tylko_planuja(korzen: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _polecenie(korzen, "hasla", "produkcja") == 0
    assert capsys.readouterr().out.count("BRAK ") == 24
    assert not (korzen / "produkcja" / "home" / "sekrety").exists()


def test_hasla_zaklada_pliki_0600_i_nie_nadpisuje_istniejacych(korzen: Path) -> None:
    assert _polecenie(korzen, "hasla", "produkcja", "--wykonaj") == 0
    plik = korzen / "produkcja" / "home" / "sekrety" / "valkey-haslo"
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
    plik = korzen / "wspolne" / "przedsionki" / "valkey" / "users.acl"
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
    haslo = (korzen / "produkcja" / "billing" / "sekrety" / "valkey-haslo").read_text().strip()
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
    wartosci = wczytaj_wartosci(KORZEN / "serwer" / f"wartosci-valkey-{instancja}.env")
    tekst = konfiguracje.renderuj(czytaj(SZABLON), wartosci)
    wpisy = {w.split()[0]: w.split()[1:] for w in tekst.splitlines() if w and w[0] != "#"}
    assert wpisy["port"] == ["0"]
    assert wpisy["unixsocketperm"] == ["770"]
    assert wpisy["unixsocket"] == [f"/run/danaco-nexus-gniazda/{instancja}/valkey.sock"]
    assert wpisy["aclfile"] == [
        valkey_acl.sciezka_acl(Path(valkey_acl.KORZEN_SRODOWISK), instancja).as_posix()
    ]
    assert "requirepass" not in wpisy
    assert "{{" not in tekst
