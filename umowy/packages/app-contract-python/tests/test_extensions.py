# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
import json
from pathlib import Path

import pytest

from nexus_app_contract.extensions import (
    SPECIFICATION,
    validate_declaration,
    validate_declaration_file,
)
from nexus_app_contract.schemas import contracts_dir

FIXTURES = contracts_dir() / "extensions" / "fixtures"
VALID = sorted((FIXTURES / "valid").glob("*.json"))
INVALID = sorted((FIXTURES / "invalid").glob("*.json"))

EXPECTED_FRAGMENT = {
    "aplikacja-premium-agent": "app: niedozwolona wartość 'agent'",
    "brak-pola-premium-provider": "brak wymaganego pola: premium_provider",
    "brak-pola-status": "brak wymaganego pola: status",
    "dana-bez-required": "data[0]: brak wymaganego pola: required",
    "dana-enum-bez-values": "data[0]: brak wymaganego pola: values",
    "dana-typ-string": "data[0].type: niedozwolona wartość 'string'",
    "dostawca-mail": "premium_provider: niedozwolona wartość 'mail'",
    "free-behavior-visible": "free_behavior: niedozwolona wartość 'visible'",
    "home-lejek-poczty": "funnel.viewed: wartość musi być równa 'home.premium_extension.viewed'",
    "identyfikator-dwa-segmenty": "extensions[0].id: wartość 'mail.summarize'",
    "identyfikator-obcej-aplikacji": "extensions[0].id: wartość 'cloud.thread.summarize'",
    "lejek-bez-activated": "funnel: brak wymaganego pola: activated",
    "lejek-obcej-aplikacji": "funnel.viewed: wartość musi być równa 'mail.premium_extension.viewed'",
    "miejsce-bez-anchor": "place: brak wymaganego pola: anchor",
    "miejsce-sidebar": "place.placement: niedozwolona wartość 'sidebar'",
    "pole-spoza-schematu-dana": "data[0]: pole spoza schematu: description",
    "pole-spoza-schematu-korzen": "deklaracja: pole spoza schematu: provider",
    "pole-spoza-schematu-lejek": "funnel: pole spoza schematu: clicked",
    "pole-spoza-schematu-miejsce": "place: pole spoza schematu: icon",
    "pole-spoza-schematu-punkt": "extensions[0]: pole spoza schematu: color",
    "pusta-lista-punktow": "extensions: lista musi mieć co najmniej 1 element",
    "route-bez-ukosnika": "place.route: wartość 'mail/compose'",
    "schema-version-2": "schema_version: wartość musi być równa 1",
    "status-enabled": "status: niedozwolona wartość 'enabled'",
    "title-key-bez-premium": "title_key: wartość 'mail.thread.summarize'",
    "trigger-bez-prefiksu": "place.trigger: wartość 'mail-thread-summarize'",
    "user-input-tekst": "user_input: niewłaściwy typ wartości 'tak'",
    "zakresy-bez-nexus-agent": "required_scopes: lista nie zawiera wymaganego elementu",
    "zakresy-duplikat": "required_scopes: elementy listy muszą być unikalne",
    "zakresy-puste": "required_scopes: lista musi mieć co najmniej 1 element",
}


def test_fixtures_maja_co_najmniej_15_przypadkow():
    assert len(VALID) + len(INVALID) >= 15
    assert len(VALID) >= 5
    assert len(INVALID) >= 10


def test_kazdy_niepoprawny_przypadek_ma_oczekiwany_komunikat():
    assert {p.stem for p in INVALID} == set(EXPECTED_FRAGMENT)


@pytest.mark.parametrize("path", VALID, ids=lambda p: p.stem)
def test_poprawna_deklaracja_przyjeta(path):
    assert validate_declaration_file(path) == []


@pytest.mark.parametrize("path", INVALID, ids=lambda p: p.stem)
def test_niepoprawna_deklaracja_odrzucona_z_odwolaniem_do_zalacznika_a8(path):
    errors = validate_declaration_file(path)
    assert errors
    assert all(error.endswith(f"({SPECIFICATION})") for error in errors)
    assert any(EXPECTED_FRAGMENT[path.stem] in error for error in errors)


def test_plik_z_polem_spoza_schematu_wskazuje_pole_i_zalacznik():
    document = json.loads((FIXTURES / "valid" / "mail-punkt-teaser.json").read_text("utf-8"))
    document["extensions"][0]["color"] = "red"
    assert validate_declaration(document) == [
        "extensions[0]: pole spoza schematu: color (architektura-nexus.md zał. A.8)"
    ]


def test_brakujacy_plik_i_niepoprawny_json_zglaszane_bez_wyjatku(tmp_path: Path):
    broken = tmp_path / "premium.json"
    broken.write_text("{", encoding="utf-8")
    assert "niepoprawny JSON" in validate_declaration_file(broken)[0]
    assert "nie można odczytać pliku" in validate_declaration_file(tmp_path / "brak.json")[0]


def test_nie_obiekt_odrzucony():
    assert "niewłaściwy typ" in validate_declaration([])[0]
