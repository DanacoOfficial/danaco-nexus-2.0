# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_shell_context.py
# Responsibility:   Implements test_shell_context.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy

import pytest
from contracts_helpers import FIXTURY, KONTRAKTY, wczytaj
from jsonschema import Draft202012Validator

SCHEMAT = wczytaj(KONTRAKTY / "shell-context" / "shell-context.schema.json")
PRZYKLAD = SCHEMAT["examples"][0]
WALIDATOR = Draft202012Validator(SCHEMAT)


def zmien(**zmiany):
    wynik = copy.deepcopy(PRZYKLAD)
    for klucz, wartosc in zmiany.items():
        wynik[klucz] = wartosc
    return wynik


def test_schemat_poprawny_i_przyklad_przechodzi():
    Draft202012Validator.check_schema(SCHEMAT)
    WALIDATOR.validate(PRZYKLAD)


def test_premium_z_active_false_odrzucony():
    assert not WALIDATOR.is_valid(zmien(plan="premium", active=False))
    assert WALIDATOR.is_valid(zmien(plan="premium", active=True))


def test_adres_aplikacji_inny_niz_https_odrzucony():
    przyklad = copy.deepcopy(PRZYKLAD)
    przyklad["apps"][0]["url"] = "http://home.danaco-nexus.pl/"
    assert not WALIDATOR.is_valid(przyklad)
    przyklad["apps"][0]["url"] = "javascript:alert(1)"
    assert not WALIDATOR.is_valid(przyklad)


@pytest.mark.parametrize("pole", ["sub", "org", "picture", "limits"])
def test_pola_wycofane_odrzucone(pole):
    assert not WALIDATOR.is_valid({**PRZYKLAD, pole: "x"})


def test_picture_w_user_odrzucone():
    przyklad = copy.deepcopy(PRZYKLAD)
    przyklad["user"]["picture"] = "https://example.org/a.png"
    assert not WALIDATOR.is_valid(przyklad)
    przyklad = copy.deepcopy(PRZYKLAD)
    przyklad["user"]["sub"] = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b"
    assert not WALIDATOR.is_valid(przyklad)


def test_rozszerzenia_przy_pustej_liscie_uslug_odrzucone():
    rozszerzenie = {
        "id": "mail.message.actions.summarize",
        "point": "mail.message.actions",
        "service": "agent",
        "label": "Podsumuj",
        "icon": "sparkles",
        "action": {"method": "POST", "path": "/api/agent/v1/actions", "kind": "run"},
    }
    assert not WALIDATOR.is_valid(zmien(extensions=[rozszerzenie]))
    assert WALIDATOR.is_valid(zmien(services=["agent"], extensions=[rozszerzenie]))


def test_brak_wymaganego_pola_odrzucony():
    przyklad = copy.deepcopy(PRZYKLAD)
    del przyklad["degraded"]
    assert not WALIDATOR.is_valid(przyklad)


FIXTURES = FIXTURY / "shell-context"
VALID_FIXTURES = sorted((FIXTURES / "valid").glob("*.json"))
INVALID_FIXTURES = sorted((FIXTURES / "invalid").glob("*.json"))
EXPECTED_VALID_NAMES = {
    "free",
    "trial",
    "unverified",
    "personal-premium",
    "business-member",
    "degraded-billing",
}


def test_six_valid_fixtures_present():
    assert {p.stem for p in VALID_FIXTURES} == EXPECTED_VALID_NAMES


@pytest.mark.parametrize("path", VALID_FIXTURES, ids=lambda p: p.stem)
def test_valid_fixture_passes(path):
    assert list(WALIDATOR.iter_errors(wczytaj(path))) == []


@pytest.mark.parametrize("path", INVALID_FIXTURES, ids=lambda p: p.stem)
def test_invalid_fixture_rejected(path):
    assert not WALIDATOR.is_valid(wczytaj(path))


def test_trial_and_unverified_have_no_premium():
    for name in ("trial", "unverified"):
        context = wczytaj(FIXTURES / "valid" / f"{name}.json")
        assert context["plan"] == "free"
        assert context["services"] == []
        assert context["extensions"] == []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
