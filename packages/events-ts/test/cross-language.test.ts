// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/cross-language.test.ts
// Responsibility:   Implements cross-language.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { spawnSync } from "node:child_process";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect } from "vitest";
import { Consumer } from "../src/consumer.js";
import { encodeEnvelope, parseEnvelope, type Envelope } from "../src/envelope.js";
import { servicesAvailable, test, waitFor } from "./support/bus.js";
import { publish, rawClient } from "./support/consumer-tools.js";
import { FILE_GROUP, fileEvent } from "./support/samples.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const PEER = join(HERE, "support", "python", "cross_peer.py");
const PYTHON_PROJECT = resolve(HERE, "..", "..", "..", "..", "platforma");
const STREAM = "nexus:events:cloud";

/** Funkcja zwraca interpreter z biblioteką nexus-events: DANACO_NEXUS_2_EVENTS_TEST_PYTHON albo `uv run --python
/** 3.12` w projekcie Pythona repozytorium (platforma). */
function pythonCommand(): string[] | null {
  const explicit = process.env["DANACO_NEXUS_2_EVENTS_TEST_PYTHON"];
  if (explicit) return [explicit];
  const uv = spawnSync("sh", ["-c", "command -v uv"]).stdout.toString().trim();
  if (uv === "") return null;
  const command = [uv, "run", "--python", "3.12", "--no-sync", "python"];
  // Bez zsynchronizowanego środowiska `platforma/` partner nie zaimportuje nexus_events, więc test jest pomijany, a nie czerwony.
  const probe = spawnSync(command[0] as string, [...command.slice(1), "-c", "import nexus_events"], {
    cwd: PYTHON_PROJECT,
    timeout: 60_000,
  });
  return probe.status === 0 ? command : null;
}

const python = pythonCommand();
// Pełna kontrola jakości ustawia DANACO_NEXUS_2_EVENTS_TEST_REQUIRE_PYTHON=1: brak partnera Pythona jest wtedy błędem, nie pominięciem.
if (python === null && process.env["DANACO_NEXUS_2_EVENTS_TEST_REQUIRE_PYTHON"] === "1") {
  throw new Error("test krzyżowy wymaga interpretera z nexus_events (DANACO_NEXUS_2_EVENTS_TEST_PYTHON albo uv sync w platforma/)");
}

function runPeer(mode: "publish" | "consume", databaseUrl: string, socket: string): { id: string; bytes: string } {
  const [command, ...prefix] = python as string[];
  const result = spawnSync(command as string, [...prefix, "-I", PEER, mode, databaseUrl, socket], {
    cwd: PYTHON_PROJECT,
    encoding: "utf-8",
    timeout: 60_000,
  });
  if (result.status !== 0) throw new Error(`partner Python zakończył się kodem ${result.status}: ${result.stderr}`);
  return JSON.parse(result.stdout.trim().split("\n").at(-1) as string);
}

describe.skipIf(!servicesAvailable || python === null)("test krzyżowy Python i TypeScript", () => {
  test("zdarzenie z Pythona jest odebrane w TypeScripcie, koperta bajtowo zgodna", async ({ database, valkey }) => {
    const sent = runPeer("publish", database.url, valkey.socket);
    const client = rawClient(valkey);
    const entries = (await client.call("XRANGE", STREAM, "-", "+")) as [string, string[]][];
    expect(entries).toHaveLength(1);
    const streamBytes = entries[0]?.[1]?.[1] as string;
    client.disconnect();
    const received: Envelope[] = [];
    const consumer = new Consumer({
      group: FILE_GROUP,
      handler: async (envelope) => void received.push(envelope),
      settings: valkey.settings(),
      pool: database.pool,
      config: { blockMs: 200 },
    });
    await consumer.ensureGroups();
    expect(await consumer.readOnce()).toBe(1);
    await consumer.close();
    expect(received).toHaveLength(1);
    expect(received[0]?.["id"]).toBe(sent.id);
    expect(encodeEnvelope(received[0] as Envelope)).toBe(streamBytes);
    expect(encodeEnvelope(parseEnvelope(streamBytes))).toBe(streamBytes);
  });

  test("zdarzenie z TypeScriptu jest odebrane w Pythonie, koperta bajtowo zgodna", async ({ database, valkey }) => {
    const envelope = fileEvent();
    await publish(database, valkey, [envelope]);
    const client = rawClient(valkey);
    await waitFor(async () => ((await client.call("XLEN", STREAM)) as number) === 1);
    const entries = (await client.call("XRANGE", STREAM, "-", "+")) as [string, string[]][];
    const streamBytes = entries[0]?.[1]?.[1] as string;
    client.disconnect();
    expect(parseEnvelope(streamBytes)["id"]).toBe(envelope["id"]);
    const received = runPeer("consume", database.url, valkey.socket);
    expect(received.id).toBe(envelope["id"]);
    expect(received.bytes).toBe(streamBytes);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
