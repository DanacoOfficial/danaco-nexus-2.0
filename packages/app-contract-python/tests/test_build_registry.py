# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_build_registry.py
# Responsibility:   Implements test_build_registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from nexus_app_contract.cli import main
from nexus_app_contract.schemas import contracts_dir

CONTRACTS = contracts_dir()
FIXTURES = CONTRACTS.parent / "fixtures"
EXAMPLES = FIXTURES / "extensions" / "declarations"
DECLARATIONS = sorted(EXAMPLES.glob("premium-extensions.*.json"))
REGISTRATION = FIXTURES / "extensions" / "registrations" / "extensions.agent.json"
REGISTRY_SCHEMA = json.loads(
    (CONTRACTS / "extensions" / "extensions-registry.schema.json").read_text("utf-8")
)


def _write(path: Path, document: object) -> Path:
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


def _load(path: Path) -> dict:
    return json.loads(path.read_text("utf-8"))


def _build(tmp_path: Path, declarations: list[Path], registrations: list[Path], *extra: str) -> int:
    arguments = ["build-registry", "--declarations", *map(str, declarations)]
    arguments += [
        "--registrations",
        *map(str, registrations),
        "--output",
        str(tmp_path / "out.json"),
    ]
    return main(arguments + list(extra))


@pytest.fixture
def mail_declaration(tmp_path: Path) -> dict:
    return _load(EXAMPLES / "premium-extensions.mail.json")


def test_jedenascie_deklaracji_wzorcowych_zlozone_zgodnie_ze_schematem(tmp_path: Path):
    assert len(DECLARATIONS) == 11
    assert _build(tmp_path, DECLARATIONS, [REGISTRATION]) == 0
    registry = _load(tmp_path / "out.json")
    assert list(Draft202012Validator(REGISTRY_SCHEMA).iter_errors(registry)) == []
    assert len(registry["extensions"]) == 5
    assert len(registry["extensions"]) + len(registry["unregistered"]) == 51
    assert {entry["service"] for entry in registry["extensions"]} == {"agent"}


def test_wynik_jest_deterministyczny_i_posortowany(tmp_path: Path):
    assert _build(tmp_path, DECLARATIONS, [REGISTRATION]) == 0
    first = (tmp_path / "out.json").read_text("utf-8")
    assert _build(tmp_path, list(reversed(DECLARATIONS)), [REGISTRATION]) == 0
    assert (tmp_path / "out.json").read_text("utf-8") == first
    identifiers = [entry["id"] for entry in json.loads(first)["extensions"]]
    assert identifiers == sorted(identifiers)


def test_zduplikowany_identyfikator_kod_1(tmp_path: Path, capsys):
    copy_path = _write(tmp_path / "mail-kopia.json", _load(DECLARATIONS[0]))
    declarations = [*DECLARATIONS, copy_path]
    assert _build(tmp_path, declarations, [REGISTRATION]) == 1
    assert "zadeklarowany 2 razy" in capsys.readouterr().err
    assert not (tmp_path / "out.json").exists()


def test_status_active_bez_rejestracji_kod_1(tmp_path: Path, capsys, mail_declaration: dict):
    mail_declaration["extensions"][0]["status"] = "active"
    mail_declaration["extensions"][0]["id"] = "mail.message.unregistered_action"
    mail_declaration["extensions"][0]["funnel"] = {
        "viewed": "mail.premium_extension.viewed",
        "activated": "mail.premium_extension.activated",
    }
    declaration = _write(tmp_path / "mail.json", mail_declaration)
    assert _build(tmp_path, [declaration], [REGISTRATION]) == 1
    assert "status active wymaga rejestracji" in capsys.readouterr().err


def test_rejestracja_nieistniejacego_punktu_kod_1(tmp_path: Path, capsys):
    registration = _load(REGISTRATION)
    registration["extensions"][0]["extension_id"] = "mail.inbox.nonexistent_point"
    path = _write(tmp_path / "extensions.json", registration)
    assert _build(tmp_path, DECLARATIONS, [path]) == 1
    assert "nieistniejący punkt mail.inbox.nonexistent_point" in capsys.readouterr().err


def test_rejestracja_przez_innego_dostawcy_niz_zadeklarowany_kod_1(tmp_path: Path, capsys):
    registration = _load(REGISTRATION)
    registration["service"] = "ai"
    for entry in registration["extensions"]:
        entry["action"]["path"] = "/api/ai/v1/actions"
        entry["requires"]["service"] = "ai"
        entry["requires"]["scopes"] = ["nexus.ai"]
    path = _write(tmp_path / "extensions.json", registration)
    assert _build(tmp_path, DECLARATIONS, [path]) == 1
    assert "deklaracja wskazuje dostawcę agent" in capsys.readouterr().err


def test_punkt_zarejestrowany_dwa_razy_kod_1(tmp_path: Path, capsys):
    other = _load(REGISTRATION)
    path = _write(tmp_path / "extensions-2.json", other)
    assert _build(tmp_path, DECLARATIONS, [REGISTRATION, path]) == 1
    assert "zarejestrowany więcej niż raz" in capsys.readouterr().err


def test_lejek_spoza_rejestru_zdarzen_kod_1(tmp_path: Path, capsys):
    events = tmp_path / "events"
    events.mkdir()
    (events / "mail.premium_extension.viewed.v1.json").write_text("{}", encoding="utf-8")
    declaration = EXAMPLES / "premium-extensions.mail.json"
    assert _build(tmp_path, [declaration], [], "--events", str(events)) == 1
    err = capsys.readouterr().err
    assert "mail.premium_extension.activated" in err
    assert "nie istnieje w rejestrze zdarzeń" in err


def test_deklaracja_niezgodna_ze_schematem_kod_1(tmp_path: Path, capsys, mail_declaration: dict):
    broken = copy.deepcopy(mail_declaration)
    broken["color"] = "red"
    declaration = _write(tmp_path / "mail.json", broken)
    assert _build(tmp_path, [declaration], []) == 1
    assert "pole spoza schematu: color" in capsys.readouterr().err


def test_rejestracja_niezgodna_ze_schematem_kod_1(tmp_path: Path, capsys):
    registration = _load(REGISTRATION)
    registration["extensions"][0]["requires"]["plan"] = "free"
    path = _write(tmp_path / "extensions.json", registration)
    assert _build(tmp_path, DECLARATIONS, [path]) == 1
    assert "extensions[0].requires.plan" in capsys.readouterr().err


def test_brakujacy_plik_deklaracji_kod_1(tmp_path: Path, capsys):
    assert _build(tmp_path, [tmp_path / "brak.json"], []) == 1
    assert "brak.json" in capsys.readouterr().err


def test_brakujacy_katalog_zdarzen_kod_1(tmp_path: Path, capsys):
    assert _build(tmp_path, DECLARATIONS, [], "--events", str(tmp_path / "brak")) == 1
    assert "brak katalogu rejestru zdarzeń" in capsys.readouterr().err


def test_wyjscie_standardowe_bez_pliku(tmp_path: Path, capsys):
    arguments = ["build-registry", "--declarations", str(DECLARATIONS[0])]
    assert main(arguments) == 0
    assert json.loads(capsys.readouterr().out)["schema_version"] == 1


def _catalog(path: Path, apps: dict) -> Path:
    return _write(path, {"schema_version": 1, "apps": apps})


def test_katalog_lejka_zgodny_kod_0(tmp_path: Path):
    catalog = _catalog(
        tmp_path / "catalog.json",
        {"mail": {"teasers": ["mail.thread.summarize"], "providers": ["agent"]}},
    )
    assert _build(tmp_path, DECLARATIONS, [REGISTRATION], "--catalog", str(catalog)) == 0


@pytest.mark.parametrize(
    ("apps", "fragment"),
    [
        ({"mail": {"teasers": ["mail.nonexistent.point"], "providers": ["agent"]}}, "nie istnieje"),
        ({"mail": {"teasers": ["mail.thread.summarize"], "providers": ["ai"]}}, "dostawca agent"),
        (
            {"home": {"teasers": ["home.dashboard.agent"], "providers": ["agent"]}},
            "żadnego punktu teaser",
        ),
        (
            {"wallet": {"teasers": ["wallet.spending.analyze"], "providers": ["agent"]}},
            "brak deklaracji",
        ),
    ],
)
def test_katalog_lejka_niezgodny_kod_1(tmp_path: Path, capsys, apps: dict, fragment: str):
    declarations = DECLARATIONS
    if "wallet" in apps:
        declarations = [path for path in DECLARATIONS if "wallet" not in path.name]
    catalog = _catalog(tmp_path / "catalog.json", apps)
    assert _build(tmp_path, declarations, [], "--catalog", str(catalog)) == 1
    assert fragment in capsys.readouterr().err


def test_katalog_lejka_niepoprawny_kod_1(tmp_path: Path, capsys):
    catalog = _write(tmp_path / "catalog.json", {"schema_version": 1})
    assert _build(tmp_path, DECLARATIONS, [], "--catalog", str(catalog)) == 1
    assert "niezgodny ze schematem" in capsys.readouterr().err
    assert _build(tmp_path, DECLARATIONS, [], "--catalog", str(tmp_path / "brak.json")) == 1

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
