# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_example_declarations.py
# Responsibility:   Implements test_example_declarations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from contracts_helpers import FIXTURY, KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator

PRZYKLADY = FIXTURY / "extensions" / "declarations"
WALIDATOR = Draft202012Validator(
    wczytaj(KONTRAKTY / "extensions" / "premium-extensions.schema.json")
)
LICZBA_PUNKTOW = {
    "home": 1,
    "mail": 5,
    "one": 8,
    "cloud": 6,
    "photos": 5,
    "calendar": 7,
    "contacts": 4,
    "password": 3,
    "wallet": 4,
    "chat": 4,
    "search": 4,
}


def deklaracja(aplikacja):
    return wczytaj(PRZYKLADY / f"premium-extensions.{aplikacja}.json")


def wszystkie_punkty():
    return [p for a in LICZBA_PUNKTOW for p in deklaracja(a)["extensions"]]


@pytest.mark.parametrize("aplikacja", LICZBA_PUNKTOW)
def test_deklaracja_wzorcowa_przechodzi_schemat(aplikacja):
    dokument = deklaracja(aplikacja)
    assert list(WALIDATOR.iter_errors(dokument)) == []
    assert dokument["app"] == aplikacja
    assert len(dokument["extensions"]) == LICZBA_PUNKTOW[aplikacja]


def test_jedenascie_deklaracji_i_unikalne_identyfikatory_punktow():
    identyfikatory = [p["id"] for p in wszystkie_punkty()]
    assert len(identyfikatory) == len(set(identyfikatory)) == sum(LICZBA_PUNKTOW.values())


def test_punkt_nalezy_do_aplikacji_deklarujacej_i_ma_nazwy_pochodne_od_identyfikatora():
    for aplikacja in LICZBA_PUNKTOW:
        for punkt in deklaracja(aplikacja)["extensions"]:
            assert punkt["id"].startswith(f"{aplikacja}.")
            assert punkt["app"] == aplikacja
            assert punkt["title_key"] == f"premium.{punkt['id']}"
            assert punkt["place"]["trigger"] == "premium-" + punkt["id"].replace(".", "-").replace(
                "_", "-"
            )
            assert punkt["action"] == punkt["id"].split(".", 2)[2]


def test_home_dashboard_agent_jest_karta_panelu_startowego():
    (punkt,) = deklaracja("home")["extensions"]
    assert punkt["id"] == "home.dashboard.agent"
    assert punkt["place"]["placement"] == "dashboard_card"
    assert punkt["data"] == []


def test_aplikacje_przegladarkowe_deklaruja_powierzchnie_browser_tylko_w_one():
    powierzchnie = {
        a: {p["place"]["surface"] for p in deklaracja(a)["extensions"]} for a in LICZBA_PUNKTOW
    }
    assert powierzchnie.pop("one") == {"browser"}
    assert all(p == {"web"} for p in powierzchnie.values())


def test_password_nie_przekazuje_agentowi_tresci_tylko_liczniki_i_identyfikatory():
    for punkt in deklaracja("password")["extensions"]:
        assert {d["type"] for d in punkt["data"]} <= {"integer", "uuid"}
        assert "nexus.password.read" not in punkt["required_scopes"]
        assert "nexus.password.write" not in punkt["required_scopes"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
