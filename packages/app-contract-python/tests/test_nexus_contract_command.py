# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/app-contract-python/tests/test_nexus_contract_command.py
# Responsibility:   Implements test_nexus_contract_command.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import json
from pathlib import Path

from nexus_app_contract.cli import main
from nexus_app_contract.schemas import contracts_dir

CONTRACTS = contracts_dir()
VALID = CONTRACTS.parent / "fixtures" / "extensions" / "valid" / "mail-point-teaser.json"
INVALID = CONTRACTS.parent / "fixtures" / "extensions" / "invalid" / "field-outside-schema-point.json"
REGISTRY = CONTRACTS.parent / "fixtures" / "app-registry" / "apps.json"


def test_validate_manifest_zgodny_plik_kod_0(capsys):
    assert main(["validate-manifest", str(VALID)]) == 0
    assert "zgodny z zał. A.8" in capsys.readouterr().out


def test_validate_manifest_plik_z_polem_spoza_schematu_kod_1_i_komunikat_a8(capsys):
    assert main(["validate-manifest", str(INVALID)]) == 1
    err = capsys.readouterr().err
    assert "pole spoza schematu: color" in err
    assert "zał. A.8" in err


def test_validate_manifest_wiele_plikow_kod_1_gdy_choc_jeden_zly(capsys):
    assert main(["validate-manifest", str(VALID), str(INVALID)]) == 1
    assert "zgodny z zał. A.8" in capsys.readouterr().out


def test_premium_targets_do_pliku_i_na_standardowe_wyjscie(tmp_path: Path, capsys):
    output = tmp_path / "premium-targets.json"
    assert main(["premium-targets", "--registry", str(REGISTRY), "--output", str(output)]) == 0
    written = json.loads(output.read_text("utf-8"))
    assert main(["premium-targets", "--registry", str(REGISTRY)]) == 0
    assert json.loads(capsys.readouterr().out) == written


def test_premium_targets_brakujacy_rejestr_kod_1(tmp_path: Path, capsys):
    assert main(["premium-targets", "--registry", str(tmp_path / "brak.json")]) == 1
    assert "brak.json" in capsys.readouterr().err


def test_premium_targets_niepoprawny_rejestr_kod_1(tmp_path: Path, capsys):
    broken = tmp_path / "apps.json"
    broken.write_text("[]", encoding="utf-8")
    assert main(["premium-targets", "--registry", str(broken)]) == 1
    assert "niezgodny ze schematem" in capsys.readouterr().err

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
