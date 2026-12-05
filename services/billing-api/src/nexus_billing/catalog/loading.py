# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/catalog/loading.py
# Responsibility:   Implements loading.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wczytanie cennika razem z katalogiem cech i poziomów oraz walidacją reguł."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from nexus_billing.catalog.pricing import PricingCatalog, PricingError, parse_pricing, read_document
from nexus_billing.catalog.validation import read_schema, validate_document
from nexus_billing.entitlements.catalog import load_catalog


def load_pricing(directory: Path) -> tuple[dict[str, Any], PricingCatalog]:
    """Zwraca dokument źródłowy i model; niezgodny cennik kończy się `PricingError` z listą naruszeń."""
    features, tiers = load_catalog()
    document = read_document(directory)
    errors = validate_document(document, read_schema(directory), tiers, features)
    if errors:
        raise PricingError("; ".join(errors))
    return document, parse_pricing(document)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
