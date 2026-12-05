# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/test_bus_metrics.py
# Responsibility:   Implements test_bus_metrics.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from nexus_events.metrics import Metrics
from prometheus_client import CollectorRegistry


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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
