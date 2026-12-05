# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki procesu w standardzie obserwowalności składników (prefiks `nexus_identity_`)."""

from __future__ import annotations

from dataclasses import dataclass

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

PREFIX = "nexus_identity"
DURATION_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)


@dataclass(frozen=True)
class Metrics:
    registry: CollectorRegistry
    requests: Counter
    duration: Histogram
    in_flight: Gauge
    dependency_up: Gauge

    @classmethod
    def create(cls, version: str, role: str, environment: str) -> Metrics:
        registry = CollectorRegistry()
        Gauge(
            f"{PREFIX}_build_info",
            "Wersja, rola i środowisko procesu",
            ["version", "role", "environment"],
            registry=registry,
        ).labels(version=version, role=role, environment=environment).set(1)
        return cls(
            registry=registry,
            requests=Counter(
                f"{PREFIX}_http_requests_total",
                "Żądania HTTP",
                ["method", "route", "status_class"],
                registry=registry,
            ),
            duration=Histogram(
                f"{PREFIX}_http_request_duration_seconds",
                "Czas obsługi żądania HTTP",
                ["method", "route"],
                buckets=DURATION_BUCKETS,
                registry=registry,
            ),
            in_flight=Gauge(
                f"{PREFIX}_http_requests_in_flight", "Żądania w toku", registry=registry
            ),
            dependency_up=Gauge(
                f"{PREFIX}_dependency_up",
                "Stan zależności (1 działa)",
                ["dependency"],
                registry=registry,
            ),
        )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
