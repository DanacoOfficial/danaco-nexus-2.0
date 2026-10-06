from nexus_builder_domain.metrics import Metrics
from prometheus_client import generate_latest


def test_build_info_carries_version_and_role() -> None:
    metrics = Metrics.create("1.2.3", "api")
    text = generate_latest(metrics.registry).decode()
    assert 'nexus_builder_build_info{role="api",version="1.2.3"} 1.0' in text


def test_registries_are_independent() -> None:
    first, second = Metrics.create("1", "api"), Metrics.create("1", "worker")
    first.requests.labels("GET", "/x", "2xx").inc()
    assert "nexus_builder_http_requests_total{" not in generate_latest(second.registry).decode()


def test_dependency_gauge_is_labelled() -> None:
    metrics = Metrics.create("1", "api")
    metrics.dependency_up.labels("database").set(0)
    assert (
        'nexus_builder_dependency_up{dependency="database"} 0.0'
        in generate_latest(metrics.registry).decode()
    )
