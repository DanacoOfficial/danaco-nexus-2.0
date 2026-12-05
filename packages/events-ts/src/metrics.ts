// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/metrics.ts
// Responsibility:   Implements metrics.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Metryki biblioteki w formacie tekstowym Prometheusa (`/metrics` wystawia szkielet usługi). */
type Labels = readonly string[];

class Series {
  private readonly values = new Map<string, number>();

  constructor(
    readonly name: string,
    readonly help: string,
    readonly kind: "counter" | "gauge",
    readonly labelNames: Labels,
  ) {}

  private key(labels: Labels): string {
    return JSON.stringify(labels);
  }

  add(labels: Labels, delta: number): void {
    this.values.set(this.key(labels), (this.values.get(this.key(labels)) ?? 0) + delta);
  }

  set(labels: Labels, value: number): void {
    this.values.set(this.key(labels), value);
  }

  render(): string[] {
    const metric = this.kind === "counter" ? `${this.name}_total` : this.name;
    const lines = [`# HELP ${metric} ${this.help}`, `# TYPE ${metric} ${this.kind}`];
    for (const [key, value] of this.values) {
      const labels = JSON.parse(key) as string[];
      const pairs = this.labelNames.map((name, i) => `${name}="${escapeLabel(labels[i] ?? "")}"`);
      lines.push(`${metric}{${pairs.join(",")}} ${value}`);
    }
    return lines;
  }
}

function escapeLabel(value: string): string {
  return value.replaceAll("\\", "\\\\").replaceAll("\n", "\\n").replaceAll('"', '\\"');
}

/** Prefiks `nexus_events_` i etykieta `component` (jedna biblioteka, jeden pulpit). */
export class Metrics {
  private readonly series: Series[] = [];
  private readonly published = this.make("published", "Zdarzenia opublikowane w strumieniu", "counter", ["type"]);
  private readonly consumed = this.make("consumed", "Zdarzenia przetworzone przez grupę", "counter", ["group", "type"]);
  private readonly dead = this.make("dead", "Zdarzenia przeniesione do strumienia martwych", "counter", ["group"]);
  private readonly unknownVersion = this.make("unknown_version", "Zdarzenia z wyższą wersją danych niż znana", "counter", ["type"]);
  private readonly pending = this.make("pending", "Wpisy dostarczone, a niepotwierdzone", "gauge", ["group"]);
  private readonly lagSeconds = this.make("lag_seconds", "Wiek najstarszego niepotwierdzonego wpisu grupy", "gauge", ["group"]);
  private readonly outboxOldestSeconds = this.make("outbox_oldest_seconds", "Wiek najstarszego nieopublikowanego wiersza", "gauge", []);
  private readonly streamBytes = this.make("stream_bytes", "Pamięć zajęta przez strumień", "gauge", ["stream"]);

  constructor(private readonly component: string) {}

  private make(name: string, help: string, kind: "counter" | "gauge", labels: Labels): Series {
    const series = new Series(`nexus_events_${name}`, help, kind, ["component", ...labels]);
    this.series.push(series);
    return series;
  }

  incPublished(type: string): void {
    this.published.add([this.component, type], 1);
  }

  incConsumed(group: string, type: string): void {
    this.consumed.add([this.component, group, type], 1);
  }

  incDead(group: string): void {
    this.dead.add([this.component, group], 1);
  }

  incUnknownVersion(type: string): void {
    this.unknownVersion.add([this.component, type], 1);
  }

  setPending(group: string, value: number): void {
    this.pending.set([this.component, group], value);
  }

  setLag(group: string, seconds: number): void {
    this.lagSeconds.set([this.component, group], seconds);
  }

  setOutboxOldest(seconds: number): void {
    this.outboxOldestSeconds.set([this.component], seconds);
  }

  setStreamBytes(stream: string, value: number): void {
    this.streamBytes.set([this.component, stream], value);
  }

  render(): string {
    return `${this.series.flatMap((s) => s.render()).join("\n")}\n`;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
