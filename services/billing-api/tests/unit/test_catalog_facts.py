# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_catalog_facts.py
# Responsibility:   Implements test_catalog_facts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""`python -m nexus_billing.catalog.facts`: lista faktów, `--check` i zapis `docs/architecture/billing/pricing-facts.md`."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_billing.catalog.facts import build_facts, gross_minor, main
from nexus_billing.catalog.loading import load_pricing
from nexus_billing.entitlements.catalog import load_tiers
from support import CATALOG_DIRECTORY, REPOSITORY_ROOT

FACTS_FILE = REPOSITORY_ROOT / "docs" / "architecture" / "billing" / "pricing-facts.md"


def test_check_passes_on_repository() -> None:
    assert (
        main(["--directory", str(CATALOG_DIRECTORY), "--file", str(FACTS_FILE), "--check"]) == 0
    )


def test_check_fails_when_file_is_stale(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stale = tmp_path / "FAKTY.md"
    stale.write_text("stare\n", encoding="utf-8")
    assert main(["--directory", str(CATALOG_DIRECTORY), "--file", str(stale), "--check"]) == 1
    assert "--write" in capsys.readouterr().err


def test_write_then_check_passes(tmp_path: Path) -> None:
    target = tmp_path / "FAKTY.md"
    arguments = ["--directory", str(CATALOG_DIRECTORY), "--file", str(target)]
    assert main([*arguments, "--write"]) == 0
    assert main([*arguments, "--check"]) == 0
    assert target.read_text(encoding="utf-8") == FACTS_FILE.read_text(encoding="utf-8")


def test_check_fails_on_broken_price_list(tmp_path: Path) -> None:
    (tmp_path / "pricing.json").write_text("{}", encoding="utf-8")
    (tmp_path / "pricing.schema.json").write_text(
        (CATALOG_DIRECTORY / "pricing.schema.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    assert main(["--directory", str(tmp_path), "--file", str(FACTS_FILE), "--check"]) == 1


def test_json_output_lists_every_plan(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--directory", str(CATALOG_DIRECTORY), "--json"]) == 0
    facts = json.loads(capsys.readouterr().out)
    assert [item["code"] for item in facts] == [
        "free",
        "standard",
        "premium",
        "professional",
        "business",
        "ultra",
    ]
    assert facts[2]["limits"]["storage.bytes"] == 1_073_741_824


def test_facts_come_from_tiers_and_work_scope_multipliers() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    facts = {item.code: item for item in build_facts(catalog, load_tiers())}
    assert [
        facts[code].work_scope_multiplier
        for code in ("premium", "professional", "business", "ultra")
    ] == [1, 5, 5, 20]
    assert facts["standard"].work_scope_multiplier == 0
    assert facts["standard"].limits["storage.bytes"] == 104_857_600


@pytest.mark.parametrize(("net", "gross"), [(850, 1046), (8900, 10947), (0, 0), (24900, 30627)])
def test_gross_price_rounds_half_up(net: int, gross: int) -> None:
    assert gross_minor(net, 23) == gross

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
