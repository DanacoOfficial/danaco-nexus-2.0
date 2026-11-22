# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Rejestr składników: 26 wpisów, konwencja środowisk z architektura-platforma.md 5.1.1, porty i limity."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any

import pytest

from services.registry import (
    BAZY_I_ROLE_ZAJETE,
    JEDNOSTKI_ZAJETE,
    KLUCZE_LIMITOW,
    KONTA_ZAJETE,
    PULA_PRZEDSIONKOW,
    SRODOWISKA,
    jednostki_srodowiska,
    nazwa_jednostki,
    nazwy_wszystkich_jednostek,
    porty_zajete,
    wczytaj_rejestr,
    wszystkie_porty,
)

SLOWNIK_SKLADNIKOW = [
    ("home", "home"),
    ("tozsamosc", "identity"),
    ("platforma", "platform"),
    ("platnosci", "billing"),
    ("design", "design"),
    ("witryna", "website"),
    ("migracja", "migracja"),
    ("mail", "mail"),
    ("one", "one"),
    ("cloud", "cloud"),
    ("photos", "photos"),
    ("calendar", "calendar"),
    ("contacts", "contacts"),
    ("password", "password"),
    ("wallet", "wallet"),
    ("chat", "chat"),
    ("search", "search"),
    ("agent-nexus", "agent"),
    ("ai", "ai"),
    ("memory", "memory"),
    ("workspace", "workspace"),
    ("builder", "builder"),
    ("studio", "studio"),
    ("video", "video"),
    ("audio", "audio"),
    ("agents", "agents"),
]
SKLADNIKI_BEZ_KONTA = {"design", "migracja"}
SKLADNIKI_Z_TRZECIM_PORTEM_PROCESOW = {"mail", "workspace", "builder", "agents"}
PRZESUNIECIA = {"produkcja": (0, 1), "przedsionek": (5, 6), "test": (7, 8)}
PODSTAWA_UID = {"produkcja": 1100, "test": 1200, "przedsionek": 1300}
PRZYROSTEK_KONTA = {"produkcja": "", "test": "-test", "przedsionek": "-przedsionek"}
PRZYROSTEK_BAZY = {"produkcja": "", "test": "_test", "przedsionek": "_przedsionek"}
SLOWA_ZAREZERWOWANE = {"produkcja", "test", "przedsionek", "api", "worker", "postgres", "valkey"}
NAZWA_SEKRETU = re.compile(r"[a-z0-9][a-z0-9.-]*")


@pytest.fixture(scope="module")
def rejestr() -> list[dict[str, Any]]:
    return wczytaj_rejestr()


def _konta(rejestr: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    return [
        (srodowisko, dane)
        for skladnik in rejestr
        for srodowisko, dane in skladnik["srodowiska"].items()
    ]


def _bazy_i_role(rejestr: list[dict[str, Any]]) -> list[str]:
    nazwy: list[str] = []
    for _, dane in _konta(rejestr):
        for klucz in ("baza", "rola_app", "rola_migrator"):
            if klucz in dane:
                nazwy.append(dane[klucz])
        for dodatkowa in dane.get("bazy_dodatkowe", []):
            nazwy += [dodatkowa["baza"], dodatkowa["rola_app"]]
    return nazwy


def test_rejestr_ma_26_skladnikow_w_kolejnosci_pozycji(rejestr):
    assert len(rejestr) == 26
    assert [(w["id"], w["id_kodu"]) for w in rejestr] == SLOWNIK_SKLADNIKOW
    assert [w["n"] for w in rejestr] == list(range(26))


def test_konwencja_identyfikatory_kodu_poza_nazwami_zajetymi(rejestr):
    kody = [w["id_kodu"] for w in rejestr]
    assert len(set(kody)) == 26
    assert not set(kody) & SLOWA_ZAREZERWOWANE
    for kod in kody:
        assert re.fullmatch(r"[a-z]+", kod), kod
        assert f"danaco-nexus-2-{kod}" not in JEDNOSTKI_ZAJETE
        assert f"nexus-{kod}" not in KONTA_ZAJETE
        assert f"nexus_{kod}" not in BAZY_I_ROLE_ZAJETE


def test_konwencja_nazwy_kont_uid_baz_i_rol(rejestr):
    for skladnik in rejestr:
        kod, n = skladnik["id_kodu"], skladnik["n"]
        for srodowisko, dane in skladnik["srodowiska"].items():
            przedrostek = "danaco-nexus" if (kod, srodowisko) == ("platform", "test") else "nexus"
            assert dane["konto"] == f"{przedrostek}-{kod}{PRZYROSTEK_KONTA[srodowisko]}"
            assert dane["uid"] == PODSTAWA_UID[srodowisko] + n
            if "baza" not in dane:
                continue
            baza = f"nexus_{kod}{PRZYROSTEK_BAZY[srodowisko]}"
            assert dane["baza"] == baza
            assert dane["rola_app"] == f"{baza}_app"
            assert dane["rola_migrator"] == f"{baza}_migrator"
            assert dane["valkey"] == baza


def test_konwencja_konta_jednostki_i_bazy_tylko_tam_gdzie_wynika_z_tabeli_5_3(rejestr):
    bez_konta = {w["id"] for w in rejestr if not w["srodowiska"]}
    assert bez_konta == SKLADNIKI_BEZ_KONTA
    website = next(w for w in rejestr if w["id"] == "witryna")
    assert list(website["srodowiska"]) == ["produkcja"]
    assert "baza" not in website["srodowiska"]["produkcja"]
    assert all(j["srodowiska"] == ["produkcja"] for j in website["jednostki"]), (
        "jednostki SEO witryny tylko w produkcji"
    )
    for skladnik in rejestr:
        if skladnik["id"] in SKLADNIKI_BEZ_KONTA | {"witryna"}:
            continue
        assert list(skladnik["srodowiska"]) == list(SRODOWISKA)
        assert all("baza" in dane for dane in skladnik["srodowiska"].values())
    assert next(w for w in rejestr if w["id"] == "migracja")["konto_uslugi"] == "nexus-platform"


def test_konta_i_uid_sa_unikalne_i_w_limitach(rejestr):
    konta = _konta(rejestr)
    nazwy = [dane["konto"] for _, dane in konta]
    uid = [dane["uid"] for _, dane in konta]
    assert len(nazwy) == len(set(nazwy)) == len(uid) == len(set(uid))
    assert max(len(nazwa) for nazwa in nazwy) == 27
    assert max(nazwy, key=len) == "nexus-workspace-przedsionek"
    assert all(len(nazwa) <= 32 for nazwa in nazwy)
    assert all(re.fullmatch(r"(danaco-)?nexus-[a-z]+(-test|-przedsionek)?", nazwa) for nazwa in nazwy)
    assert all(1100 <= u <= 1325 for u in uid)
    assert not set(nazwy) & KONTA_ZAJETE


def test_role_i_bazy_unikalne_do_63_znakow_poza_nazwami_zajetymi(rejestr):
    nazwy = _bazy_i_role(rejestr)
    assert len(nazwy) == len(set(nazwy))
    assert max(len(nazwa) for nazwa in nazwy) <= 63
    role_skladnikow = [n for n in nazwy if "_nextcloud" not in n]
    assert max(role_skladnikow, key=len) == "nexus_workspace_przedsionek_migrator"
    assert len("nexus_workspace_przedsionek_migrator") == 36
    assert not set(nazwy) & BAZY_I_ROLE_ZAJETE
    assert all(re.fullmatch(r"[a-z][a-z0-9_]*", nazwa) for nazwa in nazwy)


def test_cloud_ma_baze_nextcloud_oddzielna_od_bazy_skladnika(rejestr):
    cloud = next(w for w in rejestr if w["id"] == "cloud")
    for srodowisko, dane in cloud["srodowiska"].items():
        sufiks = PRZYROSTEK_BAZY[srodowisko]
        assert dane["bazy_dodatkowe"] == [
            {
                "baza": f"nexus_cloud_nextcloud{sufiks}",
                "rola_app": f"nexus_cloud_nextcloud{sufiks}_app",
            }
        ]


def test_konwencja_nazwy_jednostek_z_identyfikatora_kodu_i_roli(rejestr):
    for skladnik in rejestr:
        for jednostka in skladnik["jednostki"]:
            if jednostka.get("nazwa_niestandardowa"):
                assert jednostka["nazwa"].startswith("danaco-nexus-")
                assert jednostka["nazwa"].endswith("@") or jednostka["rola"] in {
                    "doctor-ostrzezenia",
                    "przedsionek-sprzatanie",
                    "valkey-events",
                    "valkey-events-staging",
                }
                continue
            rola = jednostka["rola"]
            oczekiwana = f"danaco-nexus-2-{skladnik['id_kodu']}" + (f"-{rola}" if rola else "")
            assert jednostka["nazwa"] == oczekiwana
            assert set(jednostka["srodowiska"]) <= set(SRODOWISKA)
            assert jednostka["rodzaj"] in {"usluga", "jednorazowa"}


def test_nazwy_jednostek_sa_unikalne_i_poza_nazwami_zajetymi(rejestr):
    pary = list(nazwy_wszystkich_jednostek(rejestr))
    nazwy = [nazwa for _, nazwa in pary]
    szablony_instancji = [nazwa for nazwa in nazwy if nazwa.endswith("@")]
    assert Counter(szablony_instancji) == {
        n: 3 if "doctor" in n else 1 for n in set(szablony_instancji)
    }
    nazwy = [nazwa for nazwa in nazwy if not nazwa.endswith("@")]
    assert len(nazwy) == len(set(nazwy))
    assert not set(nazwy) & JEDNOSTKI_ZAJETE
    assert (
        nazwa_jednostki({"nazwa": "danaco-nexus-2-mail-control", "srodowiska": ["test"]}, "test")
        == "danaco-nexus-2-mail-control-test"
    )
    assert (
        nazwa_jednostki(
            {"nazwa": "danaco-nexus-2-platform-doctor@", "nazwa_niestandardowa": True},
            "przedsionek",
        )
        == "danaco-nexus-2-platform-doctor@"
    )
    zegary = [
        nazwa_jednostki(j, srodowisko) + ".timer"
        for s in rejestr
        for j in s["jednostki"]
        if j.get("zegar")
        for srodowisko in j["srodowiska"]
    ]
    assert "danaco-nexus-2-billing-raport-marzy-przedsionek.timer" in zegary
    assert max(len(zegar) for zegar in zegary) <= 64


def test_kazda_jednostka_ma_limity_i_on_failure(rejestr):
    for skladnik in rejestr:
        for jednostka in skladnik["jednostki"]:
            miejsce = jednostka["nazwa"]
            assert jednostka["on_failure"] == "danaco-nexus-2-powiadom@%n.service", miejsce
            limity = jednostka["limity"]
            assert tuple(limity) == KLUCZE_LIMITOW, miejsce
            assert limity["MemorySwapMax"] == "0"
            assert limity["OOMPolicy"] == "continue"
            assert isinstance(limity["TasksMax"], int) and limity["TasksMax"] > 0
            assert 1 <= limity["CPUWeight"] <= 10000
            assert re.fullmatch(r"\d+[MG]|\d+%", limity["MemoryHigh"]), miejsce
            assert re.fullmatch(r"\d+[MG]|\d+%", limity["MemoryMax"]), miejsce


def test_limity_pamieci_high_nie_przekracza_max(rejestr):
    from services.registry import bajty

    ram = 125 * 1024**3
    for skladnik in rejestr:
        for jednostka in skladnik["jednostki"]:
            limity = jednostka["limity"]
            assert bajty(limity["MemoryHigh"], ram) <= bajty(limity["MemoryMax"], ram)


def test_wartosci_zadane_przez_wlascicieli_skladnikow_sa_w_rejestrze(rejestr):
    jednostki = {j["nazwa"]: j["limity"] for s in rejestr for j in s["jednostki"]}
    assert jednostki["danaco-nexus-2-home"]["MemoryMax"] == "512M"
    assert jednostki["danaco-nexus-2-home"]["TasksMax"] == 256
    assert jednostki["danaco-nexus-2-home-events"]["MemoryMax"] == "256M"
    assert jednostki["danaco-nexus-2-home-events"]["TasksMax"] == 64
    agent = jednostki["danaco-nexus-2-agent-worker"]
    assert (agent["MemoryHigh"], agent["MemoryMax"], agent["TasksMax"], agent["CPUWeight"]) == (
        "32%",
        "40%",
        4096,
        50,
    )
    assert jednostki["danaco-nexus-2-workspace-terminal"]["MemoryMax"] == "8G"
    assert jednostki["danaco-nexus-2-cloud-nextcloud"]["MemoryMax"] == "4G"
    assert jednostki["danaco-nexus-2-cloud-nextcloud"]["TasksMax"] == 1024
    assert jednostki["danaco-nexus-2-mail-stalwart"]["MemoryMax"] == "3G"


def test_wyjatki_utwardzenia_maja_uzasadnienie(rejestr):
    z_wyjatkami = {
        j["nazwa"]: j["wyjatki_utwardzenia"]
        for s in rejestr
        for j in s["jednostki"]
        if "wyjatki_utwardzenia" in j
    }
    assert set(z_wyjatkami) == {"danaco-nexus-2-agent-worker", "danaco-nexus-2-workspace-terminal"}
    for wyjatki in z_wyjatkami.values():
        for wyjatek in wyjatki:
            assert wyjatek["opcje"] and len(wyjatek["uzasadnienie"]) > 40


def test_jednostki_srodowiska_wybiera_wedlug_listy_srodowisk(rejestr):
    platforma = next(w for w in rejestr if w["id"] == "platforma")
    produkcja = {j["rola"] for j in jednostki_srodowiska(platforma, "produkcja")}
    test = {j["rola"] for j in jednostki_srodowiska(platforma, "test")}
    assert {"doctor-ostrzezenia", "przedsionek-sprzatanie"} <= produkcja
    assert not {"doctor-ostrzezenia", "przedsionek-sprzatanie"} & test
    assert "doctor" in test


def test_migracje_maja_jednostke_dla_kazdego_skladnika_z_baza(rejestr):
    for skladnik in rejestr:
        role = [j["rola"] for j in skladnik["jednostki"]]
        ma_baze = any("baza" in dane for dane in skladnik["srodowiska"].values())
        if skladnik["id"] == "migracja":
            continue
        assert ("migracje" in role) == ma_baze, skladnik["id"]
        assert role.count("migracje") <= 1


def test_porty_produkcji_w_bloku_skladnika_i_unikalne_na_serwerze(rejestr):
    wszystkie: list[int] = []
    for skladnik in rejestr:
        poczatek = 9200 + 10 * skladnik["n"]
        assert skladnik["blok_portow"] == [poczatek, poczatek + 9]
        porty = skladnik["porty"]
        if skladnik["id"] in SKLADNIKI_BEZ_KONTA | {"witryna"}:
            assert porty == {"zarezerwowane": True}
            continue
        for srodowisko, (http, wewnetrzny) in PRZESUNIECIA.items():
            assert porty[srodowisko]["http"] == poczatek + http
            assert porty[srodowisko]["wewnetrzny"] == poczatek + wewnetrzny
        for numer in porty["produkcja"].values():
            assert poczatek <= numer <= poczatek + 9
        for srodowisko in SRODOWISKA:
            wszystkie += list(porty[srodowisko].values())
    assert len(wszystkie) == len(set(wszystkie))
    assert not any(9460 <= numer < 9500 for numer in wszystkie)
    assert not any(8930 <= numer <= 8999 or numer == 9180 for numer in wszystkie)


def test_porty_dodatkowe_procesow_zgodne_z_regula_przesuniec(rejestr):
    for skladnik in rejestr:
        produkcja = skladnik["porty"].get("produkcja", {})
        poczatek = skladnik["blok_portow"][0]
        dodatkowe = {n: p for n, p in produkcja.items() if n not in ("http", "wewnetrzny")}
        for numer in dodatkowe.values():
            assert poczatek + 2 <= numer <= poczatek + 4
            assert numer != poczatek + 9
        if poczatek + 4 in dodatkowe.values():
            assert skladnik["id"] in SKLADNIKI_Z_TRZECIM_PORTEM_PROCESOW


def test_kazdy_port_dodatkowy_nalezy_do_jednej_jednostki(rejestr):
    for skladnik in rejestr:
        produkcja = skladnik["porty"].get("produkcja", {})
        uzyte: list[str] = []
        for jednostka in skladnik["jednostki"]:
            uzyte += jednostka.get("porty", [])
            for porty_instancji in jednostka.get("instancje", {}).values():
                uzyte += porty_instancji
        assert sorted(uzyte) == sorted(produkcja), skladnik["id"]
        assert set(uzyte) == set(produkcja)


def test_pula_przedsionkow_wskazuje_porty_dodatkowe_do_przydzialu(rejestr):
    liczba = 0
    for skladnik in rejestr:
        porty = skladnik["porty"]
        pula = porty.get("pula_przedsionkow", [])
        dodatkowe = set(porty.get("produkcja", {})) - {"http", "wewnetrzny"}
        lokalne = set(porty.get("lokalne", {}))
        assert set(pula) <= dodatkowe | lokalne
        assert len(pula) == len(set(pula))
        liczba += len(pula)
    assert liczba == 31
    assert len(PULA_PRZEDSIONKOW) == 40


def test_kolizje_nazw_portow_w_skladniku_wykluczone(rejestr):
    for skladnik in rejestr:
        for porty in skladnik["porty"].values():
            if isinstance(porty, dict):
                assert all(isinstance(numer, int) for numer in porty.values())


def test_plik_caddy_i_hosty_skladnikow(rejestr):
    hosty = Counter()
    for skladnik in rejestr:
        caddy = skladnik["caddy"]
        if skladnik["id"] == "design":
            assert caddy["plik"] is None
        else:
            assert caddy["plik"] == f"nexus-{skladnik['id_kodu']}.caddy"
        hosty.update(caddy["hosty"] + caddy.get("hosty_po_dns", []))
    # do czasu domen 2.0 hosty są puste; gdy wrócą, żaden nie może się powtarzać
    assert max(hosty.values(), default=1) == 1
    for skladnik in rejestr:
        for host in skladnik["caddy"]["hosty"]:
            assert re.fullmatch(r"[a-z0-9.-]+", host)
    produkcyjne = [
        h for s in rejestr for h in s["caddy"]["hosty"] if h.endswith(".danaco-nexus.pl")
    ]
    assert "danaco-nexus.pl" not in produkcyjne


def test_rejestr_nie_zaklada_domen_do_czasu_domen_2_0(rejestr):
    # Domeny danaco-nexus.pl obsługuje Nexus 1.0; składniki 2.0 działają tylko na 127.0.0.1.
    for skladnik in rejestr:
        assert skladnik["caddy"]["hosty"] == [], skladnik["id"]
        assert skladnik["caddy"]["fragmenty_hostow_wspolnych"] == [], skladnik["id"]


def test_qdrant_tylko_dla_memory(rejestr):
    z_qdrantem = {w["id"]: w["qdrant"] for w in rejestr if "qdrant" in w}
    assert z_qdrantem == {"memory": {"token": "qdrant-token", "kolekcje": "memory"}}
    assert "qdrant-token" in next(w for w in rejestr if w["id"] == "memory")["sekrety"]


def test_manifest_sekretow_zawiera_same_nazwy_plikow(rejestr):
    for skladnik in rejestr:
        sekrety = skladnik["sekrety"]
        assert len(sekrety) == len(set(sekrety))
        assert all(NAZWA_SEKRETU.fullmatch(nazwa) for nazwa in sekrety), skladnik["id"]
        if any("valkey" in dane for dane in skladnik["srodowiska"].values()):
            assert "valkey-haslo" in sekrety
        if skladnik["porty"].get("produkcja"):
            assert "klucz-uslugi.pem" in sekrety


def test_trwale_katalogi_danych_dla_skladnikow_z_kontem(rejestr):
    for skladnik in rejestr:
        katalogi = skladnik["katalogi_trwale"]
        if skladnik["id"] == "design":
            assert katalogi == []
        else:
            assert katalogi[0] == "dane"
            assert set(katalogi) <= {"dane", "uzytkownicy"}
    uzytkownicy = {w["id"] for w in rejestr if "uzytkownicy" in w["katalogi_trwale"]}
    assert uzytkownicy == {"cloud", "photos", "workspace", "builder", "studio", "video", "audio"}


def test_porty_rejestru_poza_portami_zajetymi_i_uprzywilejowanymi(rejestr):
    zajete = porty_zajete()
    assert {25, 80, 443, 5433, 8981, 8991, 16379} <= zajete
    porty = [numer for skladnik in rejestr for numer in wszystkie_porty(skladnik)]
    assert not set(porty) & zajete
    assert all(numer >= 1024 for numer in porty)


def test_porty_lokalne_poczty_w_puli_przedsionkow_i_unikalne(rejestr):
    mail = next(w for w in rejestr if w["id"] == "mail")
    assert "publiczne" not in mail["porty"]
    lokalne = list(mail["porty"]["lokalne"].values())
    assert all(numer in PULA_PRZEDSIONKOW for numer in lokalne)
    pozostale = [
        numer
        for skladnik in rejestr
        for klucz, porty in skladnik["porty"].items()
        if isinstance(porty, dict) and klucz != "lokalne"
        for numer in porty.values()
    ]
    assert len(lokalne) == len(set(lokalne))
    assert not set(lokalne) & set(pozostale)


def test_nazwy_jednostek_ze_srodowiskami_nie_przecinaja_nazw_nexusa_1(rejestr):
    nazwy = {nazwa for _, nazwa in nazwy_wszystkich_jednostek(rejestr)}
    assert not nazwy & JEDNOSTKI_ZAJETE
    assert not {nazwa + ".target" for nazwa in nazwy} & JEDNOSTKI_ZAJETE
    assert all(n.startswith("danaco-nexus-2-") or "valkey-events" in n for n in nazwy)
