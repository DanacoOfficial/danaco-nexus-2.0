import { PostgreSqlContainer, type StartedPostgreSqlContainer } from '@testcontainers/postgresql';
import { RedisContainer, type StartedRedisContainer } from '@testcontainers/redis';
import { GenericContainer, Wait, type StartedTestContainer } from 'testcontainers';
import type { TestProject } from 'vitest/node';

/**
 * Jedna para kontenerów na cały przebieg testów; każdy plik testów dostaje własną bazę (test/database.ts).
 * Na hostach z bezrootowym podmanem DOCKER_HOST wskazuje gniazdo użytkownika, a Ryuk (sprzątacz Testcontainers)
 * jest wyłączony, bo wymaga uprzywilejowanego gniazda — kontenery zatrzymuje teardown poniżej.
 */
let postgres: StartedPostgreSqlContainer | undefined;
let redis: StartedRedisContainer | undefined;
let mailpit: StartedTestContainer | undefined;

export async function setup(project: TestProject): Promise<void> {
  if (
    process.env.DOCKER_HOST === undefined &&
    process.env.XDG_RUNTIME_DIR !== undefined &&
    !process.env.CI
  ) {
    process.env.DOCKER_HOST = `unix://${process.env.XDG_RUNTIME_DIR}/podman/podman.sock`;
    process.env.TESTCONTAINERS_RYUK_DISABLED = 'true';
  }
  [postgres, redis, mailpit] = await Promise.all([
    new PostgreSqlContainer('docker.io/library/postgres:17-alpine').start(),
    new RedisContainer('docker.io/library/redis:7-alpine').start(),
    // Prawdziwy serwer SMTP z API do odczytu wiadomości — testy klikają linki z faktycznie wysłanych e-maili.
    new GenericContainer('docker.io/axllent/mailpit:v1.31.3')
      .withExposedPorts(1025, 8025)
      .withWaitStrategy(Wait.forHttp('/readyz', 8025))
      .start(),
  ]);
  project.provide('smtpUrl', `smtp://${mailpit.getHost()}:${mailpit.getMappedPort(1025)}`);
  project.provide(
    'mailpitApi',
    `http://${mailpit.getHost()}:${mailpit.getMappedPort(8025)}/api/v1`,
  );
  project.provide('postgresAdminUrl', postgres.getConnectionUri());
  project.provide('redisUrl', redis.getConnectionUrl());
}

export async function teardown(): Promise<void> {
  await Promise.all([postgres?.stop(), redis?.stop(), mailpit?.stop()]);
}

declare module 'vitest' {
  export interface ProvidedContext {
    postgresAdminUrl: string;
    redisUrl: string;
    smtpUrl: string;
    mailpitApi: string;
  }
}
