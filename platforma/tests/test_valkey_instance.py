# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Prawdziwa instancja Valkey z wyrenderowanym `users.acl`: NOAUTH, NOPERM, kontrola i `ACL LOAD`."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from paths import SZABLONY
from server import secrets_write, valkey_acl
from server.secrets_manifest import KATALOG_SRODOWISKA
from server.valkey_acl_check import kontrola_gniazda, kontrola_pliku
from server.valkey_client import BladOdpowiedzi, jako_uzytkownik, wyslij
from services import configs
from services.files import czytaj
from services.registry import wczytaj_rejestr
from services.valkey_acl import KATALOG_INSTANCJI, UZYTKOWNIK_ADMINISTRATORA

SERWER = shutil.which("valkey-server")
pytestmark = pytest.mark.skipif(SERWER is None, reason="brak valkey-server w PATH")
REJESTR = wczytaj_rejestr()
SZABLON = SZABLONY / "valkey-ecosystem" / "valkey.conf.template"


class Instancja:
    def __init__(self, nazwa: str, korzen: Path, katalog: Path, gniazdo: str) -> None:
        self.nazwa, self.korzen, self.katalog, self.gniazdo = nazwa, korzen, katalog, gniazdo

    def haslo(self, srodowisko: str, skladnik: str) -> str:
        sciezka = (
            self.korzen / KATALOG_SRODOWISKA[srodowisko] / skladnik / "secrets" / "valkey-haslo"
        )
        return sciezka.read_text(encoding="utf-8").strip()

    def jako(self, uzytkownik: str, srodowisko: str, skladnik: str, *polecenie: str) -> object:
        haslo = self.haslo(srodowisko, skladnik)
        return jako_uzytkownik(self.gniazdo, uzytkownik, haslo, [polecenie])[0]


def _katalogi_srodowisk(korzen: Path) -> None:
    for skladnik in REJESTR:
        for srodowisko in ("produkcja", "test", "przedsionek"):
            (korzen / KATALOG_SRODOWISKA[srodowisko] / skladnik["id_kodu"]).mkdir(parents=True)
    for katalog in KATALOG_INSTANCJI.values():
        (korzen / katalog / "shared").mkdir(parents=True, exist_ok=True)


def _uruchom(nazwa: str, korzen: Path, katalog: Path, gniazdo: str) -> subprocess.Popen[bytes]:
    wartosci = {
        "VALKEY_INSTANCJA": nazwa,
        "VALKEY_GNIAZDO": gniazdo,
        "VALKEY_DANE": str(katalog),
        "VALKEY_ACL": str(katalog / "users.acl"),
        "VALKEY_MAXMEMORY": "64mb",
    }
    konfiguracja = katalog / "valkey.conf"
    konfiguracja.write_text(configs.renderuj(czytaj(SZABLON), wartosci), encoding="utf-8")
    proces = subprocess.Popen(
        [SERWER or "", str(konfiguracja), "--supervised", "no", "--logfile", str(katalog / "log")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(100):
        if os.path.exists(gniazdo):
            return proces
        time.sleep(0.05)
    proces.kill()
    raise AssertionError("Valkey nie utworzył gniazda")


@pytest.fixture(params=["produkcja", "przedsionki"])
def instancja(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Instancja]:
    nazwa: str = request.param
    monkeypatch.setattr(secrets_write, "ustaw_wlasciciela", lambda deskryptor, konto: None)
    # Ścieżka gniazda uniksowego ma limit ok. 107 znaków, więc katalog roboczy jest krótki.
    katalog = Path(tempfile.mkdtemp(prefix="vk-"))
    korzen = katalog / "srodowiska"
    _katalogi_srodowisk(korzen)
    valkey_acl.zaloz_hasla(REJESTR, korzen, nazwa, wykonaj=True)
    tekst = valkey_acl.renderuj(REJESTR, korzen, nazwa)
    dane = katalog / "dane"
    dane.mkdir()
    valkey_acl.zapisz_acl(dane / "users.acl", tekst, None)
    proces = _uruchom(nazwa, korzen, dane, str(katalog / "v.sock"))
    try:
        yield Instancja(nazwa, korzen, dane, str(katalog / "v.sock"))
    finally:
        proces.terminate()
        proces.wait(timeout=10)
        shutil.rmtree(katalog)


def _blad(odpowiedz: object, kod: str) -> bool:
    return isinstance(odpowiedz, BladOdpowiedzi) and odpowiedz.zaczyna(kod)


def test_ping_bez_uwierzytelnienia_daje_noauth(instancja: Instancja) -> None:
    assert _blad(wyslij(instancja.gniazdo, [("PING",)])[0], "NOAUTH")
    assert kontrola_gniazda(instancja.gniazdo) == []


def test_zle_haslo_jest_odrzucone(instancja: Instancja) -> None:
    odpowiedz = jako_uzytkownik(instancja.gniazdo, "default", "x" * 40, [("PING",)])[0]
    assert _blad(odpowiedz, "WRONGPASS")


def test_uzytkownik_dziala_na_swoim_prefiksie_i_nie_siega_cudzego(instancja: Instancja) -> None:
    if instancja.nazwa == "produkcja":
        wlasny, cudzy, uzytkownik, srodowisko = "home:x", "billing:x", "nexus_home", "produkcja"
    else:
        wlasny, cudzy = "staging:home:x", "test:home:x"
        uzytkownik, srodowisko = "nexus_home_przedsionek", "przedsionek"
    assert instancja.jako(uzytkownik, srodowisko, "home", "SET", wlasny, "1") == "OK"
    assert instancja.jako(uzytkownik, srodowisko, "home", "GET", wlasny) == b"1"
    assert _blad(instancja.jako(uzytkownik, srodowisko, "home", "GET", cudzy), "NOPERM")
    assert _blad(instancja.jako(uzytkownik, srodowisko, "home", "GET", "billing:x"), "NOPERM")


def test_uzytkownik_nie_ma_polecen_administracyjnych_ani_cudzych_kanalow(
    instancja: Instancja,
) -> None:
    uzytkownik, srodowisko = ("nexus_home", "produkcja")
    if instancja.nazwa == "przedsionki":
        uzytkownik, srodowisko = "nexus_home_test", "test"
    for polecenie in (("FLUSHALL",), ("CONFIG", "GET", "dir"), ("ACL", "LIST"), ("KEYS", "*")):
        assert _blad(instancja.jako(uzytkownik, srodowisko, "home", *polecenie), "NOPERM")
    prefiks = "test." if srodowisko == "test" else ""
    assert _blad(
        instancja.jako(uzytkownik, srodowisko, "home", "PUBLISH", f"{prefiks}billing.x", "m"),
        "NOPERM",
    )


def test_kontrola_pliku_akceptuje_plik_uzywany_przez_instancje(instancja: Instancja) -> None:
    tekst = czytaj(instancja.katalog / "users.acl")
    assert kontrola_pliku(tekst, REJESTR, instancja.nazwa) == []


def test_acl_load_po_rotacji_hasla_bez_restartu(instancja: Instancja) -> None:
    srodowisko = "produkcja" if instancja.nazwa == "produkcja" else "test"
    uzytkownik = "nexus_billing" if srodowisko == "produkcja" else "nexus_billing_test"
    stare = instancja.haslo(srodowisko, "billing")
    sciezka = (
        instancja.korzen / KATALOG_SRODOWISKA[srodowisko] / "billing" / "secrets" / "valkey-haslo"
    )
    secrets_write.zapisz_sekret(sciezka, "n" * 48, "root")
    tekst = valkey_acl.renderuj(REJESTR, instancja.korzen, instancja.nazwa)
    valkey_acl.zapisz_acl(instancja.katalog / "users.acl", tekst, None)
    valkey_acl.zaladuj(instancja.korzen, instancja.nazwa, instancja.gniazdo)
    assert _blad(jako_uzytkownik(instancja.gniazdo, uzytkownik, stare, [("PING",)])[0], "WRONGPASS")
    assert jako_uzytkownik(instancja.gniazdo, uzytkownik, "n" * 48, [("PING",)]) == ["PONG"]


def test_administrator_nie_czyta_kluczy(instancja: Instancja) -> None:
    haslo = valkey_acl.sciezka_hasla_administratora(instancja.korzen, instancja.nazwa)
    odpowiedz = jako_uzytkownik(
        instancja.gniazdo,
        UZYTKOWNIK_ADMINISTRATORA,
        haslo.read_text(encoding="utf-8").strip(),
        [("GET", "home:x"), ("PING",)],
    )
    assert _blad(odpowiedz[0], "NOPERM")
    assert odpowiedz[1] == "PONG"
