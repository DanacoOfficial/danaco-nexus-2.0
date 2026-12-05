// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { consumerName, createSettings, SettingsError, settingsFromEnvironment } from "../src/config.js";
import { deadStreamName, dedupKey, keyPrefix, streamName, UnknownEnvironmentError } from "../src/streams.js";

describe("prefiks środowiska", () => {
  it.each([
    ["produkcja", ""],
    ["test", "test:"],
    ["przedsionek", "staging:"],
  ])("%s daje prefiks %j", (environment, prefix) => {
    expect(streamName(environment, "cloud")).toBe(`${prefix}nexus:events:cloud`);
    expect(deadStreamName(environment, "search.indexer")).toBe(`${prefix}nexus:events:dead:search.indexer`);
    expect(dedupKey(environment, "g", "abc")).toBe(`${prefix}nexus:dedup:g:abc`);
  });

  it("odrzuca nieznane środowisko, także nazwy z prototypu", () => {
    expect(() => keyPrefix("beta")).toThrow(UnknownEnvironmentError);
    expect(() => keyPrefix("constructor")).toThrow(UnknownEnvironmentError);
    expect(() => createSettings({ environment: "beta", valkeySocket: "/x" })).toThrow(UnknownEnvironmentError);
  });
});

describe("ustawienia ze środowiska", () => {
  let directory: string;
  beforeEach(() => {
    directory = mkdtempSync(join(tmpdir(), "nx-settings-"));
  });
  afterEach(() => rmSync(directory, { recursive: true, force: true }));

  it("czyta hasło tylko z pliku", () => {
    const passwordFile = join(directory, "valkey-password");
    writeFileSync(passwordFile, "tajne\n");
    const settings = settingsFromEnvironment({
      NEXUS_ENVIRONMENT: "test",
      NEXUS_EVENTS_VALKEY_SOCKET: "/run/x.sock",
      NEXUS_EVENTS_VALKEY_USER: "nexus_cloud_test",
      NEXUS_EVENTS_VALKEY_PASSWORD_FILE: passwordFile,
    });
    expect([settings.environment, settings.valkeyUsername]).toEqual(["test", "nexus_cloud_test"]);
    expect(settings.valkeyPassword).toBe("tajne");
  });

  it("brak zmiennych daje czytelny błąd", () => {
    expect(() => settingsFromEnvironment({})).toThrow(SettingsError);
    expect(() => settingsFromEnvironment({})).toThrow(/NEXUS_ENVIRONMENT/);
  });

  it("nazwa konsumenta to host i pid", () => {
    const name = consumerName();
    expect(name.slice(0, name.lastIndexOf("-"))).not.toBe("");
    expect(name.slice(name.lastIndexOf("-") + 1)).toMatch(/^\d+$/);
  });
});
