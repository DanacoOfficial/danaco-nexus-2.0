# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki Prometheus w formacie tekstowym, wystawiane na porcie wewnętrznym."""

from __future__ import annotations

from typing import Any

from nexus_billing.config import COMPONENT
from nexus_billing.credits import ledger
from nexus_billing.stripe import metrics as stripe_metrics

CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"


def render(report: dict[str, Any], price_mismatches: int | None = None) -> str:
    """Funkcja zwraca informację o wydaniu, wynik kontroli gotowości i liczbę cen Stripe różnych od
    cennika (gauge)."""
    labels = f'component="{COMPONENT}",environment="{report["environment"]}",version="{report["version"]}"'
    lines = [
        "# TYPE nexus_billing_info gauge",
        f"nexus_billing_info{{{labels}}} 1",
        "# TYPE nexus_billing_check_ok gauge",
    ]
    lines += [
        f'nexus_billing_check_ok{{name="{check["name"]}"}} {int(check["ok"])}'
        for check in report["checks"]
    ]
    if price_mismatches is not None:
        lines += [
            "# TYPE nexus_billing_catalog_price_mismatch gauge",
            f"nexus_billing_catalog_price_mismatch {price_mismatches}",
        ]
    lines += [
        "# TYPE nexus_billing_charge_capped_total counter",
        f"nexus_billing_charge_capped_total {ledger.charge_capped_total}",
    ]
    return "\n".join(lines) + "\n" + stripe_metrics.render()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
