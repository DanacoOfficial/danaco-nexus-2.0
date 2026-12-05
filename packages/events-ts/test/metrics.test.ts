// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/metrics.test.ts
// Responsibility:   Implements metrics.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { Metrics } from "../src/metrics.js";

describe("metryki", () => {
  it("mają prefiks nexus_events_ i etykietę component", () => {
    const metrics = new Metrics("cloud");
    metrics.incPublished("cloud.file.created");
    metrics.incConsumed("photos.ingest", "cloud.file.created");
    metrics.incDead("photos.ingest");
    metrics.incUnknownVersion("cloud.file.created");
    metrics.setPending("photos.ingest", 3);
    metrics.setLag("photos.ingest", 1.5);
    metrics.setOutboxOldest(7);
    metrics.setStreamBytes("nexus:events:cloud", 2048);
    const lines = metrics.render().split("\n");
    for (const line of [
      'nexus_events_published_total{component="cloud",type="cloud.file.created"} 1',
      'nexus_events_consumed_total{component="cloud",group="photos.ingest",type="cloud.file.created"} 1',
      'nexus_events_dead_total{component="cloud",group="photos.ingest"} 1',
      'nexus_events_unknown_version_total{component="cloud",type="cloud.file.created"} 1',
      'nexus_events_pending{component="cloud",group="photos.ingest"} 3',
      'nexus_events_lag_seconds{component="cloud",group="photos.ingest"} 1.5',
      'nexus_events_outbox_oldest_seconds{component="cloud"} 7',
      'nexus_events_stream_bytes{component="cloud",stream="nexus:events:cloud"} 2048',
    ]) {
      expect(lines).toContain(line);
    }
  });

  it("zlicza kolejne zdarzenia i opisuje typy metryk", () => {
    const metrics = new Metrics("cloud");
    metrics.incPublished("a.b.c");
    metrics.incPublished("a.b.c");
    const text = metrics.render();
    expect(text).toContain('nexus_events_published_total{component="cloud",type="a.b.c"} 2');
    expect(text).toContain("# TYPE nexus_events_published_total counter");
    expect(text).toContain("# TYPE nexus_events_pending gauge");
  });

  it("ucieka cudzysłowy w etykietach", () => {
    const metrics = new Metrics('x"y');
    metrics.incDead("g");
    expect(metrics.render()).toContain('component="x\\"y"');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
