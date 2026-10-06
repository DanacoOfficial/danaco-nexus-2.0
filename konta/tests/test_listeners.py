"""Zestaw nasłuchów procesu zależy od roli."""

from dataclasses import replace

from nexus_identity.app import create_listeners
from nexus_identity.config import Role
from nexus_identity.health import HealthRegistry
from nexus_identity.metrics import Metrics
from settings import make_settings


def test_api_has_public_and_internal_listener(
    healthy_registry: HealthRegistry, metrics: Metrics
) -> None:
    listeners = create_listeners(make_settings(), healthy_registry, metrics)
    assert [listener.port for listener in listeners] == [9217, 9218]


def test_worker_has_no_listener(healthy_registry: HealthRegistry, metrics: Metrics) -> None:
    assert create_listeners(make_settings(Role.WORKER), healthy_registry, metrics) == []


def test_api_without_ports_has_no_listener(
    healthy_registry: HealthRegistry, metrics: Metrics
) -> None:
    settings = replace(make_settings(), http_port=None)
    assert create_listeners(settings, healthy_registry, metrics) == []
