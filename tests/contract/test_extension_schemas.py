# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_extension_schemas.py
# Responsibility:   Implements test_extension_schemas.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy

import pytest
from contracts_helpers import FIXTURY, KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator

KATALOG = KONTRAKTY / "extensions"
SCHEMAT_DEKLARACJI = wczytaj(KATALOG / "premium-extensions.schema.json")
SCHEMAT_REJESTRACJI = wczytaj(KATALOG / "extensions.schema.json")
DEKLARACJA = wczytaj(FIXTURY / "extensions" / "declarations" / "premium-extensions.mail.json")
REJESTRACJA = wczytaj(FIXTURY / "extensions" / "registrations" / "extensions.agent.json")
WALIDATOR_DEKLARACJI = Draft202012Validator(SCHEMAT_DEKLARACJI)
WALIDATOR_REJESTRACJI = Draft202012Validator(SCHEMAT_REJESTRACJI)


def punkty_spoza_deklaracji(rejestracja, deklaracje):
    zadeklarowane = {p["id"] for d in deklaracje for p in d["extensions"]}
    return [
        r["extension_id"]
        for r in rejestracja["extensions"]
        if r["extension_id"] not in zadeklarowane
    ]


def deklaracja_z(indeks=0, **zmiany):
    wynik = copy.deepcopy(DEKLARACJA)
    wynik["extensions"][indeks].update(zmiany)
    return wynik


def rejestracja_z(indeks=0, **zmiany):
    wynik = copy.deepcopy(REJESTRACJA)
    wynik["extensions"][indeks].update(zmiany)
    return wynik


def test_schematy_poprawne_i_przyklady_przechodza():
    Draft202012Validator.check_schema(SCHEMAT_DEKLARACJI)
    Draft202012Validator.check_schema(SCHEMAT_REJESTRACJI)
    WALIDATOR_DEKLARACJI.validate(DEKLARACJA)
    WALIDATOR_REJESTRACJI.validate(REJESTRACJA)


def test_przyklad_deklaruje_5_punktow_o_unikalnych_identyfikatorach_wlasnych_aplikacji():
    identyfikatory = [p["id"] for p in DEKLARACJA["extensions"]]
    assert len(identyfikatory) == len(set(identyfikatory)) == 5
    assert all(i.startswith("mail.") for i in identyfikatory)


def test_rejestracja_wzorcowa_wskazuje_tylko_zadeklarowane_punkty():
    assert punkty_spoza_deklaracji(REJESTRACJA, [DEKLARACJA]) == []


def test_rejestracja_zgodna_z_deklaracja_co_do_dostawcy_i_zakresow():
    punkty = {p["id"]: p for p in DEKLARACJA["extensions"]}
    for wpis in REJESTRACJA["extensions"]:
        punkt = punkty[wpis["extension_id"]]
        assert punkt["premium_provider"] == REJESTRACJA["service"]
        assert wpis["requires"]["scopes"] == punkt["required_scopes"]
        assert wpis["requires"]["service"] == REJESTRACJA["service"]


def test_extension_id_spoza_deklaracji_odrzucony():
    obca = rejestracja_z(extension_id="mail.thread.translate")
    assert WALIDATOR_REJESTRACJI.is_valid(obca)
    assert punkty_spoza_deklaracji(obca, [DEKLARACJA]) == ["mail.thread.translate"]
    assert not WALIDATOR_REJESTRACJI.is_valid(rejestracja_z(extension_id="notes.thread.summarize"))
    assert not WALIDATOR_REJESTRACJI.is_valid(rejestracja_z(extension_id="summarize"))


def test_deklaracja_home_dashboard_agent_przechodzi():
    punkt = copy.deepcopy(DEKLARACJA["extensions"][1])
    punkt.update(
        id="home.dashboard.agent",
        app="home",
        place={
            "surface": "web",
            "view": "dashboard",
            "anchor": "grid.agent",
            "placement": "dashboard_card",
        },
        action="open",
        title_key="premium.home.dashboard.agent",
        data=[],
        required_scopes=["nexus.agent"],
        free_behavior="hidden",
        funnel={
            "viewed": "home.premium_extension.viewed",
            "activated": "home.premium_extension.activated",
        },
    )
    assert WALIDATOR_DEKLARACJI.is_valid(
        {"schema_version": 1, "app": "home", "extensions": [punkt]}
    )


@pytest.mark.parametrize(
    "zmiany",
    [
        {"id": "cloud.thread.summarize"},
        {"app": "cloud"},
        {"id": "mail.summarize"},
        {"required_scopes": ["nexus.mail.read"]},
        {"required_scopes": []},
        {"required_scopes": ["agent"]},
        {"free_behavior": "visible"},
        {"status": "enabled"},
        {"premium_provider": "mail"},
        {
            "funnel": {
                "viewed": "cloud.premium_extension.viewed",
                "activated": "mail.premium_extension.activated",
            }
        },
        {"funnel": {"viewed": "mail.premium_extension.viewed"}},
        {"user_input": "tak"},
        {"title_key": "mail.thread.summarize"},
        {"color": "red"},
    ],
)
def test_deklaracja_z_niepoprawnym_punktem_odrzucona(zmiany):
    assert not WALIDATOR_DEKLARACJI.is_valid(deklaracja_z(1, **zmiany))


def test_deklaracja_z_polem_spoza_schematu_na_najwyzszym_poziomie_odrzucona():
    assert not WALIDATOR_DEKLARACJI.is_valid({**DEKLARACJA, "provider": "agent"})


@pytest.mark.parametrize("placement", ["sidebar", "Toolbar", ""])
def test_miejsce_spoza_listy_odrzucone(placement):
    miejsce = {**DEKLARACJA["extensions"][1]["place"], "placement": placement}
    assert not WALIDATOR_DEKLARACJI.is_valid(deklaracja_z(1, place=miejsce))


def test_dane_punktu_to_wylacznie_identyfikatory_i_parametry():
    assert not WALIDATOR_DEKLARACJI.is_valid(
        deklaracja_z(1, data=[{"name": "body", "type": "string", "required": True}])
    )
    assert not WALIDATOR_DEKLARACJI.is_valid(
        deklaracja_z(1, data=[{"name": "thread_id", "type": "jmap-id"}])
    )


def test_dana_typu_enum_wymaga_wartosci():
    bez = [{"name": "tryb", "type": "enum", "required": True}]
    z = [{"name": "tryb", "type": "enum", "required": True, "values": ["krotko", "dlugo"]}]
    assert not WALIDATOR_DEKLARACJI.is_valid(deklaracja_z(1, data=bez))
    assert WALIDATOR_DEKLARACJI.is_valid(deklaracja_z(1, data=z))


def test_deklaracja_aplikacji_spoza_free_i_home_odrzucona():
    assert not WALIDATOR_DEKLARACJI.is_valid({**DEKLARACJA, "app": "agent"})
    assert not WALIDATOR_DEKLARACJI.is_valid({**DEKLARACJA, "extensions": []})


@pytest.mark.parametrize(
    "zmiany",
    [
        {"action": {"method": "POST", "path": "/api/ai/v1/actions", "kind": "panel"}},
        {"action": {"method": "POST", "path": "/actions", "kind": "panel"}},
        {"action": {"method": "POST", "path": "/api/agent/v1/actions", "kind": "stream"}},
        {"action": {"method": "POST", "path": "/api/agent/v1/actions"}},
        {
            "requires": {
                "plan": "free",
                "service": "agent",
                "scopes": ["nexus.agent"],
                "consent": None,
            }
        },
        {
            "requires": {
                "plan": "premium",
                "service": "ai",
                "scopes": ["nexus.agent"],
                "consent": None,
            }
        },
        {
            "requires": {
                "plan": "premium",
                "service": "agent",
                "scopes": ["nexus.mail.read"],
                "consent": None,
            }
        },
        {"requires": {"plan": "premium", "service": "agent", "scopes": [], "consent": None}},
        {"requires": {"plan": "premium", "service": "agent", "scopes": ["nexus.agent"]}},
        {"label": "Podsumuj"},
    ],
)
def test_rejestracja_z_niepoprawnym_dzialaniem_odrzucona(zmiany):
    assert not WALIDATOR_REJESTRACJI.is_valid(rejestracja_z(0, **zmiany))


def test_rejestracja_nieznanej_uslugi_i_pustej_listy_odrzucona():
    assert not WALIDATOR_REJESTRACJI.is_valid({**REJESTRACJA, "service": "mail"})
    assert not WALIDATOR_REJESTRACJI.is_valid({**REJESTRACJA, "extensions": []})


def test_rejestracja_z_zgoda_pusta_i_panelem_przegladarki_przechodzi():
    wpis = {
        "extension_id": "one.sidepanel.agent",
        "action": {"method": "POST", "path": "/api/agent/v1/actions", "kind": "panel"},
        "requires": {
            "plan": "premium",
            "service": "agent",
            "scopes": ["nexus.agent"],
            "consent": None,
        },
        "panel_url": "/agent/panel/one",
    }
    assert WALIDATOR_REJESTRACJI.is_valid({**REJESTRACJA, "extensions": [wpis]})

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
