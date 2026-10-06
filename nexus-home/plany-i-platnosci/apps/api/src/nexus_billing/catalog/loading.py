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
