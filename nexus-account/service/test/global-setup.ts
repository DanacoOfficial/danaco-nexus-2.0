import { PostgreSqlContainer, type StartedPostgreSqlContainer } from '@testcontainers/postgresql';
import { RedisContainer, type StartedRedisContainer } from '@testcontainers/redis';
import type { TestProject } from 'vitest/node';

/**
 * Jedna para kontenerów na cały przebieg testów; każdy plik testów dostaje własną bazę (test/database.ts).
 * Na hostach z bezrootowym podmanem DOCKER_HOST wskazuje gniazdo użytkownika, a Ryuk (sprzątacz Testcontainers)
 * jest wyłączony, bo wymaga uprzywilejowanego gniazda — kontenery zatrzymuje teardown poniżej.
 */
let postgres: StartedPostgreSqlContainer | undefined;
let redis: StartedRedisContainer | undefined;

export async function setup(project: TestProject): Promise<void> {
  if (
    process.env.DOCKER_HOST === undefined &&
    process.env.XDG_RUNTIME_DIR !== undefined &&
    !process.env.CI
  ) {
    process.env.DOCKER_HOST = `unix://${process.env.XDG_RUNTIME_DIR}/podman/podman.sock`;
    process.env.TESTCONTAINERS_RYUK_DISABLED = 'true';
  }
  [postgres, redis] = await Promise.all([
    new PostgreSqlContainer('docker.io/library/postgres:17-alpine').start(),
    new RedisContainer('docker.io/library/redis:7-alpine').start(),
  ]);
  project.provide('postgresAdminUrl', postgres.getConnectionUri());
  project.provide('redisUrl', redis.getConnectionUrl());
}

export async function teardown(): Promise<void> {
  await Promise.all([postgres?.stop(), redis?.stop()]);
}

declare module 'vitest' {
  export interface ProvidedContext {
    postgresAdminUrl: string;
    redisUrl: string;
  }
}
