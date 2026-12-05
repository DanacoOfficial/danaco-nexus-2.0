# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/cloud-api/src/nexus_cloud/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki Prometheus usługi: metryki szyny zdarzeń i metryki HTTP w jednym rejestrze.

Zgodnie z zasadą metryk kontraktu aplikacji Free.
"""

from nexus_events import Metrics
from prometheus_client import CollectorRegistry, Counter, Histogram

COMPONENT = "cloud"
STATUS_CLASSES = {2: "2xx", 3: "3xx", 4: "4xx", 5: "5xx"}


def status_class(status_code: int) -> str:
    return STATUS_CLASSES.get(status_code // 100, "other")


class ServiceMetrics:
    def __init__(self, environment: str):
        self.registry = CollectorRegistry()
        self.bus = Metrics(COMPONENT, self.registry)
        self._environment = environment
        self._requests = Counter(
            "nexus_cloud_http_requests_total",
            "Żądania HTTP obsłużone przez usługę",
            ("environment", "status_class"),
            registry=self.registry,
        )
        self._duration = Histogram(
            "nexus_cloud_http_request_duration_seconds",
            "Czas obsługi żądania HTTP",
            ("environment",),
            registry=self.registry,
        )

    def observe_request(self, status_code: int, seconds: float) -> None:
        self._requests.labels(self._environment, status_class(status_code)).inc()
        self._duration.labels(self._environment).observe(seconds)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
