# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/tests/unit/test_pricing_catalog.py
# Responsibility:   Implements test_pricing_catalog.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Cennik `pricing.json`: schemat, reguły walidatora, plik dla witryny i polecenia `catalog`."""

from __future__ import annotations

import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from nexus_billing import cli
from nexus_billing.catalog.build import build_document, stripe_prices_document
from nexus_billing.catalog.loading import load_pricing
from nexus_billing.catalog.pricing import PricingError, to_minor
from nexus_billing.catalog.validation import read_schema, validate_document
from nexus_billing.entitlements.catalog import load_catalog
from support import CATALOG_DIRECTORY

SOURCE = CATALOG_DIRECTORY / "pricing.json"
PAID_CODES = ["standard", "premium", "professional", "business", "ultra"]


def source_document() -> dict[str, Any]:
    document: dict[str, Any] = json.loads(SOURCE.read_text(encoding="utf-8"))
    return document


def violations(document: dict[str, Any], *, source: bool = True) -> list[str]:
    features, tiers = load_catalog()
    return validate_document(
        document, read_schema(CATALOG_DIRECTORY), tiers, features, source=source
    )


def plan(document: dict[str, Any], code: str) -> dict[str, Any]:
    return next(item for item in document["plans"] if item["code"] == code)


def check_jsonschema(path: Path) -> subprocess.CompletedProcess[str]:
    command = [
        sys.executable,
        "-m",
        "check_jsonschema",
        "--schemafile",
        str(CATALOG_DIRECTORY / "pricing.schema.json"),
        str(path),
    ]
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_source_price_list_is_valid() -> None:
    assert violations(source_document()) == []


def test_source_price_list_passes_check_jsonschema() -> None:
    result = check_jsonschema(SOURCE)
    assert result.returncode == 0, result.stdout + result.stderr


def test_source_has_no_limit_numbers_only_references_to_tiers() -> None:
    document = source_document()
    assert "limits" not in json.dumps(document)
    for item in document["plans"]:
        assert not any(re.search(r"\d", line) for line in item["contents"])


def test_paid_plans_have_month_and_year_keys_with_eleven_months() -> None:
    document = source_document()
    assert [item["code"] for item in document["plans"]][1:] == PAID_CODES
    for code in PAID_CODES:
        item = plan(document, code)
        assert set(item["stripeLookupKeys"]) == {"month", "year"}
        assert to_minor(item["price"]["year"]) == 11 * to_minor(item["price"]["month"])


def test_prices_follow_the_offer() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    assert {item.code: item.month_minor for item in catalog.plans} == {
        "free": 0,
        "standard": 850,
        "premium": 8900,
        "professional": 24900,
        "business": 44900,
        "ultra": 88900,
    }
    assert catalog.vat_rate == 23
    assert catalog.top_up_amounts_minor == (2000, 5000, 10000, 15000, 20000)
    assert catalog.internal_codes == ("internal_unlimited",)


def test_built_file_matches_schema_and_every_limit_equals_tiers(tmp_path: Path) -> None:
    exit_code = cli.main(
        ["catalog", "--directory", str(CATALOG_DIRECTORY), "build", "--output", str(tmp_path)]
    )
    assert exit_code == 0
    built_path = tmp_path / "pricing.json"
    assert check_jsonschema(built_path).returncode == 0
    built = json.loads(built_path.read_text(encoding="utf-8"))
    _, tiers = load_catalog()
    for item in built["plans"]:
        assert item["limits"] == dict(tiers[item["code"]].limits)
        assert "credits_per_period" not in item["limits"]
    assert violations(built, source=False) == []
    assert built["plans"][0]["limits"]["mail.bytes"] == 52_428_800


def test_built_file_is_source_plus_limits_only() -> None:
    source = source_document()
    _, tiers = load_catalog()
    built = build_document(source, tiers)
    stripped = copy.deepcopy(built)
    for item in stripped["plans"]:
        del item["limits"]
    assert stripped == source


def test_stripe_prices_file_has_month_and_year_per_paid_plan(tmp_path: Path) -> None:
    exit_code = cli.main(
        [
            "catalog",
            "--directory",
            str(CATALOG_DIRECTORY),
            "stripe-prices",
            "--environment",
            "test",
            "--output",
            str(tmp_path),
        ]
    )
    assert exit_code == 0
    document = json.loads((tmp_path / "stripe-prices.test.json").read_text(encoding="utf-8"))
    prices = document["prices"]
    assert len(prices) == 2 * len(PAID_CODES)
    assert {price["tax_behavior"] for price in prices} == {"exclusive"}
    assert {price["currency"] for price in prices} == {"pln"}
    by_key = {price["lookup_key"]: price for price in prices}
    for code in PAID_CODES:
        assert (
            by_key[f"nexus_{code}_year"]["unit_amount"]
            == 11 * by_key[f"nexus_{code}_month"]["unit_amount"]
        )
        assert by_key[f"nexus_{code}_year"]["interval"] == "year"


def test_stripe_prices_rejects_unknown_environment() -> None:
    _, catalog = load_pricing(CATALOG_DIRECTORY)
    with pytest.raises(PricingError):
        stripe_prices_document(catalog, "production-old")


def broken_directory(tmp_path: Path, mutate: Any) -> Path:
    shutil.copytree(CATALOG_DIRECTORY, tmp_path / "catalog")
    path = tmp_path / "catalog" / "pricing.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    mutate(document)
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return tmp_path / "catalog"


def test_year_price_other_than_eleven_months_gives_exit_code_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    directory = broken_directory(
        tmp_path, lambda document: plan(document, "premium")["price"].update(year=1000)
    )
    assert cli.main(["catalog", "--directory", str(directory), "check"]) == 1
    assert "cena roczna musi być 11 × miesięczna" in capsys.readouterr().err


def test_check_passes_on_repository_catalog(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["catalog", "--directory", str(CATALOG_DIRECTORY), "check"]) == 0
    assert "Cennik poprawny" in capsys.readouterr().out


def add_limits(document: dict[str, Any]) -> None:
    plan(document, "standard")["limits"] = {"storage.bytes": 1}


def add_technical_limits(document: dict[str, Any]) -> None:
    document["topUp"]["technicalLimits"] = 1


def duplicate_code(document: dict[str, Any]) -> None:
    document["plans"].append(copy.deepcopy(plan(document, "ultra")))


def unknown_code(document: dict[str, Any]) -> None:
    document["internal"].append({"code": "gold", "purchasable": False})


def drop_plan(document: dict[str, Any]) -> None:
    document["plans"].pop()


def free_with_price(document: dict[str, Any]) -> None:
    plan(document, "free")["price"]["month"] = 1


def free_missing_app(document: dict[str, Any]) -> None:
    plan(document, "free")["apps"].remove("mail")


def premium_missing_service(document: dict[str, Any]) -> None:
    plan(document, "premium")["services"].remove("audio")


def standard_with_service(document: dict[str, Any]) -> None:
    plan(document, "standard")["services"] = ["agent"]


def paid_without_keys(document: dict[str, Any]) -> None:
    del plan(document, "business")["stripeLookupKeys"]


def wrong_key(document: dict[str, Any]) -> None:
    plan(document, "ultra")["stripeLookupKeys"]["year"] = "nexus_other_year"


def credit_word(document: dict[str, Any]) -> None:
    plan(document, "premium")["contents"].append("Czterdzieści tysięcy kredytów")


def provider_name(document: dict[str, Any]) -> None:
    plan(document, "ultra")["contents"].append("Modele Claude")


def limit_digits(document: dict[str, Any]) -> None:
    plan(document, "standard")["contents"].append("100 MB miejsca")


def template_decision(document: dict[str, Any]) -> None:
    document["decision"] = "Decyzja właściciela z <data>"


def net_false(document: dict[str, Any]) -> None:
    document["netPrices"] = False


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (add_limits, "limits"),
        (add_technical_limits, "technicalLimits"),
        (duplicate_code, "powtórzony"),
        (unknown_code, "tiers.yaml"),
        (drop_plan, "plany sprzedawane"),
        (free_with_price, "plan free"),
        (free_missing_app, "plan free"),
        (premium_missing_service, "usługi Premium"),
        (standard_with_service, "usługi Premium"),
        (paid_without_keys, "stripeLookupKeys"),
        (wrong_key, "nexus_ultra_year"),
        (credit_word, "termin wewnętrzny"),
        (provider_name, "termin wewnętrzny"),
        (limit_digits, "tiers.yaml"),
        (template_decision, "szablon"),
        (net_false, "schemat"),
    ],
)
def test_validator_rejects_broken_price_list(mutate: Any, fragment: str) -> None:
    document = source_document()
    mutate(document)
    found = violations(document)
    assert found
    assert any(fragment in item for item in found), found


def test_built_file_may_contain_limits_but_source_may_not() -> None:
    document = source_document()
    add_limits(document)
    assert violations(document, source=False) == []
    assert violations(document, source=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
