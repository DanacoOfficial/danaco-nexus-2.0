# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/contract/test_event_fixtures.py
# Responsibility:   Implements test_event_fixtures.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import pytest
from contracts_helpers import FIXTURY, ZDARZENIA, rejestr_schematow, wczytaj
from jsonschema import Draft202012Validator
from nexus_api_contracts.events import find_forbidden_fields

FIXTURES = FIXTURY / "events"
PLIKI_PRZYJETE = sorted((FIXTURES / "valid").glob("*.json"))
PLIKI_ODRZUCONE = sorted((FIXTURES / "invalid").glob("*.json"))


def bledy_schematu(plik):
    dokument = wczytaj(plik)
    nazwa = "registry.schema.json" if plik.name.startswith("registry-") else "envelope.schema.json"
    walidator = Draft202012Validator(wczytaj(ZDARZENIA / nazwa), registry=rejestr_schematow())
    return [e.message for e in walidator.iter_errors(dokument)]


def bledy_pliku(plik):
    bledy = bledy_schematu(plik)
    if bledy or plik.name.startswith("registry-"):
        return bledy
    dokument = wczytaj(plik)
    return find_forbidden_fields(dokument["type"], dokument["data"])


def test_fixtures_maja_znany_prefiks():
    for plik in PLIKI_PRZYJETE + PLIKI_ODRZUCONE:
        assert plik.name.startswith(("envelope-", "registry-")), plik.name


def test_jest_co_najmniej_20_plikow_odrzucanych_i_oba_rodzaje_schematow():
    assert len(PLIKI_ODRZUCONE) >= 20
    for prefiks in ("envelope-", "registry-"):
        assert any(p.name.startswith(prefiks) for p in PLIKI_PRZYJETE), prefiks
        assert any(p.name.startswith(prefiks) for p in PLIKI_ODRZUCONE), prefiks


def test_schematy_sa_poprawne_wg_metaschematu():
    for nazwa in ("envelope.schema.json", "registry.schema.json"):
        Draft202012Validator.check_schema(wczytaj(ZDARZENIA / nazwa))


@pytest.mark.parametrize("plik", PLIKI_PRZYJETE, ids=lambda p: p.name)
def test_plik_z_valid_jest_przyjety(plik):
    assert bledy_pliku(plik) == []


@pytest.mark.parametrize("plik", PLIKI_ODRZUCONE, ids=lambda p: p.name)
def test_plik_z_invalid_jest_odrzucony(plik):
    assert bledy_pliku(plik) != []


@pytest.mark.parametrize(
    "plik",
    [p for p in PLIKI_ODRZUCONE if p.name.startswith("envelope-field-forbidden-")],
    ids=lambda p: p.name,
)
def test_koperta_z_polem_zakazanym_jest_poprawna_wg_schematu_i_odrzucana_regula_pol(plik):
    assert bledy_schematu(plik) == []
    assert bledy_pliku(plik) != []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
