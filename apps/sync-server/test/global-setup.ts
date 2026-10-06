import { PostgreSqlContainer, type StartedPostgreSqlContainer } from '@testcontainers/postgresql';
import type { TestProject } from 'vitest/node';

/**
 * Jeden kontener PostgreSQL na cały przebieg testów; każdy plik testów dostaje własną bazę (test/database.ts).
 * Na hostach z bezrootowym podmanem DOCKER_HOST wskazuje gniazdo użytkownika, a Ryuk (sprzątacz Testcontainers)
 * jest wyłączony, bo wymaga uprzywilejowanego gniazda — kontener zatrzymuje teardown poniżej.
 */
let postgres: StartedPostgreSqlContainer | undefined;

export async function setup(project: TestProject): Promise<void> {
  if (
    process.env.DOCKER_HOST === undefined &&
    process.env.XDG_RUNTIME_DIR !== undefined &&
    !process.env.CI
  ) {
    process.env.DOCKER_HOST = `unix://${process.env.XDG_RUNTIME_DIR}/podman/podman.sock`;
    process.env.TESTCONTAINERS_RYUK_DISABLED = 'true';
  }
  postgres = await new PostgreSqlContainer('docker.io/library/postgres:17-alpine').start();
  project.provide('postgresAdminUrl', postgres.getConnectionUri());
}

export async function teardown(): Promise<void> {
  await postgres?.stop();
}

declare module 'vitest' {
  export interface ProvidedContext {
    postgresAdminUrl: string;
  }
}
