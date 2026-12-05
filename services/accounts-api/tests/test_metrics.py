# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/tests/test_metrics.py
# Responsibility:   Implements test_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki procesu: nazwy z prefiksem składnika, etykiety i wartości początkowe."""

from __future__ import annotations

from nexus_identity.metrics import DURATION_BUCKETS, PREFIX, Metrics


def test_build_info_carries_version_role_and_environment() -> None:
    metrics = Metrics.create("1.2.3", "worker", "staging")

    value = metrics.registry.get_sample_value(
        f"{PREFIX}_build_info",
        {"version": "1.2.3", "role": "worker", "environment": "staging"},
    )

    assert value == 1


def test_request_counter_is_labelled_by_method_route_and_status_class() -> None:
    metrics = Metrics.create("1.0.0", "api", "test")

    metrics.requests.labels(method="GET", route="/health", status_class="2xx").inc()

    sample = metrics.registry.get_sample_value(
        f"{PREFIX}_http_requests_total",
        {"method": "GET", "route": "/health", "status_class": "2xx"},
    )
    assert sample == 1


def test_duration_histogram_uses_declared_buckets() -> None:
    metrics = Metrics.create("1.0.0", "api", "test")

    metrics.duration.labels(method="GET", route="/health").observe(0.02)

    labels = {"method": "GET", "route": "/health"}
    count = metrics.registry.get_sample_value(
        f"{PREFIX}_http_request_duration_seconds_count", labels
    )
    first_bucket_above = metrics.registry.get_sample_value(
        f"{PREFIX}_http_request_duration_seconds_bucket", {**labels, "le": "0.025"}
    )
    below = metrics.registry.get_sample_value(
        f"{PREFIX}_http_request_duration_seconds_bucket", {**labels, "le": "0.01"}
    )
    assert (count, first_bucket_above, below) == (1, 1, 0)
    assert DURATION_BUCKETS[0] == 0.005


def test_in_flight_and_dependency_gauges_are_registered() -> None:
    metrics = Metrics.create("1.0.0", "api", "test")

    metrics.in_flight.inc()
    metrics.dependency_up.labels(dependency="database").set(1)

    assert metrics.registry.get_sample_value(f"{PREFIX}_http_requests_in_flight") == 1
    assert (
        metrics.registry.get_sample_value(f"{PREFIX}_dependency_up", {"dependency": "database"})
        == 1
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
