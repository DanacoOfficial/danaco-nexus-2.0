// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/postgres-cluster.ts
// Responsibility:   Implements postgres-cluster.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { createServer } from "node:net";
import { tmpdir, userInfo } from "node:os";
import { join } from "node:path";
import pg from "pg";
import { outboxUpgradeSql } from "@nexus/api-contracts";
import { accountLifecycleUpgradeSql } from "../../src/sql.js";

const which = (name: string) => spawnSync("sh", ["-c", `command -v ${name}`]).stdout.toString().trim();
export const INITDB = which("initdb");
export const PG_CTL = which("pg_ctl");

export interface ClusterInfo {
  root: string;
  port: number;
  sockets: string;
  user: string;
}

async function freePort(): Promise<number> {
  return new Promise((resolve, reject) => {
    const probe = createServer();
    probe.once("error", reject);
    probe.listen(0, "127.0.0.1", () => {
      const { port } = probe.address() as { port: number };
      probe.close(() => resolve(port));
    });
  });
}

function run(command: string, args: string[]): void {
  const result = spawnSync(command, args, { encoding: "utf-8" });
  if (result.status !== 0) throw new Error(`${command} zakończone kodem ${result.status}: ${result.stderr}`);
}

/** Funkcja uruchamia klaster PostgreSQL 18 na gnieździe uniksowym; adres ma postać jak w usługach:
/** `?host=<katalog>&port=<port>`. */
export async function startCluster(): Promise<ClusterInfo> {
  const root = mkdtempSync(join(tmpdir(), "nx-pg-"));
  const info = { root, port: await freePort(), sockets: join(root, "sockets"), user: userInfo().username };
  mkdirSync(info.sockets);
  run(INITDB, ["-D", join(root, "data"), "-U", info.user, "-A", "trust", "-E", "UTF8"]);
  const options = `-c port=${info.port} -c listen_addresses= -c unix_socket_directories=${info.sockets}`;
  run(PG_CTL, ["-D", join(root, "data"), "-o", options, "-w", "-l", join(root, "log"), "start"]);
  return info;
}

export function stopCluster(info: ClusterInfo): void {
  spawnSync(PG_CTL, ["-D", join(info.root, "data"), "-m", "immediate", "stop"]);
  rmSync(info.root, { recursive: true, force: true });
}

export function databaseUrl(info: ClusterInfo, database: string): string {
  return `postgresql://${info.user}@/${database}?host=${encodeURIComponent(info.sockets)}&port=${info.port}`;
}

/** Świeża baza ze schematem `app` i tabelami szyny; zwraca adres połączenia. */
export async function createDatabase(info: ClusterInfo, name: string): Promise<string> {
  const admin = new pg.Client({ connectionString: databaseUrl(info, "postgres") });
  await admin.connect();
  await admin.query(`CREATE DATABASE "${name}"`);
  await admin.end();
  const url = databaseUrl(info, name);
  const client = new pg.Client({ connectionString: url });
  await client.connect();
  await client.query("CREATE SCHEMA app");
  await client.query(outboxUpgradeSql());
  await client.query(accountLifecycleUpgradeSql());
  await client.end();
  return url;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
