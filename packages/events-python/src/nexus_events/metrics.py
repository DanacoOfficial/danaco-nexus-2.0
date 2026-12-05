# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/metrics.py
# Responsibility:   Implements metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Metryki biblioteki szyny w osobnym rejestrze Prometheusa (`/metrics` wystawia szkielet usługi)."""

from prometheus_client import CollectorRegistry, Counter, Gauge, generate_latest


class Metrics:
    """Prefiks `nexus_events_` i etykieta `component` (jedna biblioteka, jeden pulpit)."""

    def __init__(self, component: str, registry: CollectorRegistry | None = None):
        self.registry = registry or CollectorRegistry()
        self._component = component
        c = ("component",)
        self.published = Counter(
            "nexus_events_published",
            "Zdarzenia opublikowane w strumieniu",
            (*c, "type"),
            registry=self.registry,
        )
        self.consumed = Counter(
            "nexus_events_consumed",
            "Zdarzenia przetworzone przez grupę",
            (*c, "group", "type"),
            registry=self.registry,
        )
        self.dead = Counter(
            "nexus_events_dead",
            "Zdarzenia przeniesione do strumienia martwych",
            (*c, "group"),
            registry=self.registry,
        )
        self.unknown_version = Counter(
            "nexus_events_unknown_version",
            "Zdarzenia z wyższą wersją danych niż znana",
            (*c, "type"),
            registry=self.registry,
        )
        self.pending = Gauge(
            "nexus_events_pending",
            "Wpisy dostarczone, a niepotwierdzone",
            (*c, "group"),
            registry=self.registry,
        )
        self.lag_seconds = Gauge(
            "nexus_events_lag_seconds",
            "Wiek najstarszego niepotwierdzonego wpisu grupy",
            (*c, "group"),
            registry=self.registry,
        )
        self.outbox_oldest_seconds = Gauge(
            "nexus_events_outbox_oldest_seconds",
            "Wiek najstarszego nieopublikowanego wiersza",
            c,
            registry=self.registry,
        )
        self.stream_bytes = Gauge(
            "nexus_events_stream_bytes",
            "Pamięć zajęta przez strumień",
            (*c, "stream"),
            registry=self.registry,
        )

    def inc_published(self, event_type: str) -> None:
        self.published.labels(self._component, event_type).inc()

    def inc_consumed(self, group: str, event_type: str) -> None:
        self.consumed.labels(self._component, group, event_type).inc()

    def inc_dead(self, group: str) -> None:
        self.dead.labels(self._component, group).inc()

    def inc_unknown_version(self, event_type: str) -> None:
        self.unknown_version.labels(self._component, event_type).inc()

    def set_pending(self, group: str, value: int) -> None:
        self.pending.labels(self._component, group).set(value)

    def set_lag(self, group: str, seconds: float) -> None:
        self.lag_seconds.labels(self._component, group).set(seconds)

    def set_outbox_oldest(self, seconds: float) -> None:
        self.outbox_oldest_seconds.labels(self._component).set(seconds)

    def set_stream_bytes(self, stream: str, value: int) -> None:
        self.stream_bytes.labels(self._component, stream).set(value)

    def render(self) -> bytes:
        return generate_latest(self.registry)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
