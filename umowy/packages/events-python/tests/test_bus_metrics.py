from prometheus_client import CollectorRegistry

from nexus_events.metrics import Metrics


def test_nazwy_metryk_maja_prefiks_nexus_events_i_etykiete_component() -> None:
    metrics = Metrics("cloud", CollectorRegistry())
    metrics.inc_published("cloud.file.created")
    metrics.inc_consumed("photos.ingest", "cloud.file.created")
    metrics.inc_dead("photos.ingest")
    metrics.inc_unknown_version("cloud.file.created")
    metrics.set_pending("photos.ingest", 3)
    metrics.set_lag("photos.ingest", 1.5)
    metrics.set_outbox_oldest(7.0)
    metrics.set_stream_bytes("nexus:events:cloud", 2048)
    text = metrics.render().decode()
    for line in (
        'nexus_events_published_total{component="cloud",type="cloud.file.created"} 1.0',
        'nexus_events_consumed_total{component="cloud",group="photos.ingest",type="cloud.file.created"} 1.0',
        'nexus_events_dead_total{component="cloud",group="photos.ingest"} 1.0',
        'nexus_events_unknown_version_total{component="cloud",type="cloud.file.created"} 1.0',
        'nexus_events_pending{component="cloud",group="photos.ingest"} 3.0',
        'nexus_events_lag_seconds{component="cloud",group="photos.ingest"} 1.5',
        'nexus_events_outbox_oldest_seconds{component="cloud"} 7.0',
        'nexus_events_stream_bytes{component="cloud",stream="nexus:events:cloud"} 2048.0',
    ):
        assert line in text
