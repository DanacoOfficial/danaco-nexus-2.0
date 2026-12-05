# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_extensions.py
# Responsibility:   Implements test_extensions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path

import pytest
from nexus_app_contract.extensions import (
    SPECIFICATION,
    validate_declaration,
    validate_declaration_file,
)
from nexus_app_contract.schemas import contracts_dir

FIXTURES = contracts_dir().parent / "fixtures" / "extensions"
VALID = sorted((FIXTURES / "valid").glob("*.json"))
INVALID = sorted((FIXTURES / "invalid").glob("*.json"))

EXPECTED_FRAGMENT = {
    "app-premium-agent": "app: niedozwolona wartość 'agent'",
    "missing-fields-premium-provider": "brak wymaganego pola: premium_provider",
    "missing-fields-status": "brak wymaganego pola: status",
    "item-without-required": "data[0]: brak wymaganego pola: required",
    "item-enum-without-values": "data[0]: brak wymaganego pola: values",
    "item-type-string": "data[0].type: niedozwolona wartość 'string'",
    "provider-mail": "premium_provider: niedozwolona wartość 'mail'",
    "free-behavior-visible": "free_behavior: niedozwolona wartość 'visible'",
    "home-funnel-mail": "funnel.viewed: wartość musi być równa 'home.premium_extension.viewed'",
    "identifier-two-segments": "extensions[0].id: wartość 'mail.summarize'",
    "identifier-foreign-app": "extensions[0].id: wartość 'cloud.thread.summarize'",
    "funnel-without-activated": "funnel: brak wymaganego pola: activated",
    "funnel-foreign-app": "funnel.viewed: wartość musi być równa 'mail.premium_extension.viewed'",
    "placement-without-anchor": "place: brak wymaganego pola: anchor",
    "placement-sidebar": "place.placement: niedozwolona wartość 'sidebar'",
    "field-outside-schema-item": "data[0]: pole spoza schematu: description",
    "field-outside-schema-root": "deklaracja: pole spoza schematu: provider",
    "field-outside-schema-funnel": "funnel: pole spoza schematu: clicked",
    "field-outside-schema-placement": "place: pole spoza schematu: icon",
    "field-outside-schema-point": "extensions[0]: pole spoza schematu: color",
    "empty-list-points": "extensions: lista musi mieć co najmniej 1 element",
    "route-without-slash": "place.route: wartość 'mail/compose'",
    "schema-version-2": "schema_version: wartość musi być równa 1",
    "status-enabled": "status: niedozwolona wartość 'enabled'",
    "title-key-without-premium": "title_key: wartość 'mail.thread.summarize'",
    "trigger-without-prefix": "place.trigger: wartość 'mail-thread-summarize'",
    "user-input-text": "user_input: niewłaściwy typ wartości 'tak'",
    "scopes-without-nexus-agent": "required_scopes: lista nie zawiera wymaganego elementu",
    "scopes-duplicate": "required_scopes: elementy listy muszą być unikalne",
    "scopes-empty": "required_scopes: lista musi mieć co najmniej 1 element",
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
    document = json.loads((FIXTURES / "valid" / "mail-point-teaser.json").read_text("utf-8"))
    document["extensions"][0]["color"] = "red"
    assert validate_declaration(document) == [
        "extensions[0]: pole spoza schematu: color (overview.md zał. A.8)"
    ]


def test_brakujacy_plik_i_niepoprawny_json_zglaszane_bez_wyjatku(tmp_path: Path):
    broken = tmp_path / "premium.json"
    broken.write_text("{", encoding="utf-8")
    assert "niepoprawny JSON" in validate_declaration_file(broken)[0]
    assert "nie można odczytać pliku" in validate_declaration_file(tmp_path / "brak.json")[0]


def test_nie_obiekt_odrzucony():
    assert "niewłaściwy typ" in validate_declaration([])[0]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
