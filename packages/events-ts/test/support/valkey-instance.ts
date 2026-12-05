// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/valkey-instance.ts
// Responsibility:   Implements valkey-instance.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { type ChildProcess, spawn, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, rmSync, unlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { Valkey } from "iovalkey";
import { createSettings, type EventBusSettings } from "../../src/config.js";

export const VALKEY_SERVER = spawnSync("sh", ["-c", "command -v valkey-server"]).stdout.toString().trim();

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** Klasa uruchamia prawdziwy Valkey (AOF, `noeviction`) na gnieździe uniksowym w katalogu tymczasowym. */
export class ValkeyInstance {
  readonly socket: string;
  private process: ChildProcess | undefined;

  constructor(readonly root: string) {
    this.socket = join(root, "v.sock");
  }

  static async start(): Promise<ValkeyInstance> {
    const instance = new ValkeyInstance(mkdtempSync(join(tmpdir(), "nx-vk-")));
    await instance.start();
    return instance;
  }

  async start(): Promise<void> {
    this.process = spawn(
      VALKEY_SERVER,
      [
        "--port", "0",
        "--unixsocket", this.socket,
        "--unixsocketperm", "700",
        "--dir", this.root,
        "--appendonly", "yes",
        "--appendfsync", "everysec",
        "--maxmemory", "256mb",
        "--maxmemory-policy", "noeviction",
        "--save", "",
        "--logfile", join(this.root, "log"),
      ],
      { stdio: "ignore" },
    );
    for (let attempt = 0; attempt < 400; attempt += 1) {
      if (existsSync(this.socket) && (await this.loaded())) return;
      await sleep(50);
    }
    throw new Error("Valkey nie zakończył ładowania danych");
  }

  /** Gniazdo pojawia się przed końcem wczytywania AOF; do tego czasu serwer zwraca LOADING. */
  private async loaded(): Promise<boolean> {
    const probe = new Valkey({ path: this.socket, lazyConnect: true, maxRetriesPerRequest: 0 });
    probe.on("error", () => undefined);
    try {
      await probe.connect();
      await probe.ping();
      return true;
    } catch (error) {
      return !(error instanceof Error && error.message.includes("LOADING"));
    } finally {
      probe.disconnect();
    }
  }

  async stop(signal: NodeJS.Signals = "SIGTERM"): Promise<void> {
    const child = this.process;
    if (child === undefined) return;
    this.process = undefined;
    const exited = new Promise<void>((resolve) => child.once("exit", () => resolve()));
    child.kill(signal);
    await exited;
    if (existsSync(this.socket)) unlinkSync(this.socket);
  }

  async restart(): Promise<void> {
    await this.stop();
    await this.start();
  }

  settings(environment = "produkcja"): EventBusSettings {
    return createSettings({ environment, valkeySocket: this.socket });
  }

  async dispose(): Promise<void> {
    await this.stop();
    rmSync(this.root, { recursive: true, force: true });
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
